import asyncio
import sys
from pathlib import Path
from time import time
import traceback
import json
from fastapi.responses import Response as FastAPIResponse

try:
    from models.response import Response
    from logging_config import logger
    from utils.whatsapp_msgs import *
    from models.twilio import TwilioMessage
    from features.openai_feature.medical_assistant import MedicalAssistant
    from config import OpenAi
    from features.twilio_feature.send_whatsapp_msg import send_whatsapp_msg_worker
    from utils.store_health_data import store_health_data
    from models.health_data import HealthData
    from models.user_threads import UserThread
    from features.openai_feature.manage_thread import create_thread
except ImportError:
    # for single file run
    # root path of the project
    project_root = Path().resolve()
    sys.path.append(str(project_root))

    from models.response import Response
    from logging_config import logger
    from utils.whatsapp_msgs import *
    from models.twilio import TwilioMessage
    from features.openai_feature.medical_assistant import MedicalAssistant
    from config import OpenAi
    from features.twilio_feature.send_whatsapp_msg import send_whatsapp_msg_worker
    from utils.store_health_data import store_health_data
    from models.health_data import HealthData
    from models.user_threads import UserThread
    from features.openai_feature.manage_thread import create_thread

async def handle_ask_question(curr_msg: TwilioMessage, conversation_id: str, user_id: str, db_conn):

    logger.info(f"Handling ask health question")

    try:

        curr_thread: dict = await db_conn["threads"].find_one_and_update(
            {"user_id": user_id, "thread_type": "simple"},
            {"$set": {"updated_at": int(time() * 1000)}},
            projection={"thread_id": 1, "_id": 0}
        )
        
        if not curr_thread:
            logger.info(f"No existing thread found for user {user_id}, creating a new thread.")
            medical_assistant = MedicalAssistant(OpenAi.api_key)
            user_thread_res = await medical_assistant.create_thread(type_="simple", user_info=f"user_id:{user_id}")
            if user_thread_res.success:
                user_thread = user_thread_res.data["thread_id"]
                simple_thread_object = UserThread(user_id=user_id, thread_id=user_thread, thread_type="simple")
                await db_conn["threads"].insert_one(simple_thread_object.model_dump())            

            else:
                logger.error(f"Error creating thread for user {user_id}: {user_thread_res.message}")
                return Response(
                    success=0, 
                    data={
                        "reply": FastAPIResponse(content=get_xml_response(service_unavailable), media_type="application/xml")
                    }
                )
        else:
            user_thread = curr_thread.get("thread_id")

        medical_assistant = MedicalAssistant(OpenAi.api_key)
        # await medical_assistant.load_or_create_assistant()

        assistant_response: Response = await medical_assistant.ask_question(question=curr_msg.message, type_="health_question", thread_id=user_thread, user_id=user_id, db_conn=db_conn)
        
        if not assistant_response.success:
            logger.error(f"{assistant_response.message}---{assistant_response.error_code}")
            # Reply with standard message, in case GPT is raising issues
            return Response(
                success=1, 
                data={
                    "reply": FastAPIResponse(content=get_xml_response(f"We are sorry for the inconvience, Our service is currently down, thanks!{quick_menu}"), media_type="application/xml")
                }
            )

        final_response: str = assistant_response.data["reply"]
        logger.info(f"Raw health_response from assistant: {final_response}")
        # json parsing
        parts = []
        response_dict: dict = {}

        try:
            response_dict: dict = json.loads(final_response)
            if response_dict.get("intent"):
                parts.append(f"💭 {response_dict['intent']}")
            if response_dict.get("response"):
                parts.append(f"\n📋 {response_dict['response']}")
            if response_dict.get("follow_up"):
                parts.append(f"\n🤔 {response_dict['follow_up']}")
            if response_dict.get("disclaimer"):
                parts.append(f"\n⚠️ *Disclaimer:* {response_dict['disclaimer']}")
            if response_dict.get("menu_hint"):
                parts.append(f"\n📝 {response_dict['menu_hint']}")
            
        except:
            pass

        formatted = "\n".join(parts) if parts else "I understand your health concern. Please provide more details."

        logger.info(f"health_response: {formatted}")

        logger.info(f"formated health_response: {formatted}")
        
        # send response seprately message
        asyncio.create_task(
            send_whatsapp_msg_worker(
                curr_msg.mobile_number, 
                formatted,
                conversation_id=conversation_id, 
                msg_type="answer", 
                msg_category="health_question", 
                sender_id="server", 
                sender_role="server", 
                receiver_id=user_id, 
                user_id=user_id, 
                db_conn=db_conn,
                store_as_last=True, 
            )
        )
        
        temp_health_data = HealthData(
                                    user_id=user_id,
                                    question=curr_msg.message,
                                    answer=formatted,
                                    source="health_question"
                                )
        
        await store_health_data(health_data=temp_health_data, db_conn=db_conn)
        
        return Response(success=1)
        
    except Exception as e:
        tb_str = traceback.format_exc()
        exception_response = Response(message=f"Error while handling user's answer to question: {e}", error_code="10")
        logger.error(f"{exception_response.message}\n{tb_str}")
        return exception_response


#################################### file level testing #############################################
async def tester():
    medical_assistant = MedicalAssistant(OpenAi.api_key)
    # curr_user_session = await medical_assistant.create_thread(type_="simple", user_info="name:nadeem")
    curr_user_session = "thread_lpnPO4DScdjLsma2Lg5KNVs4"
    # curr_user_session = "thread_U5b4J0Qup30w3g6VOSXuJhBU"  # onboarding
    print(f"thread: {curr_user_session}")
    await medical_assistant.load_or_create_assistant()
    # medical_assistant.onboarding_started = True
    # question = medical_assistant.ask_question(question="startonboarding", thread_id=curr_user_session)
    
    # curr_user_session = medical_assistant.get_backend_thread_id_by_username(type_="onboarding", user_name="faghagkjfdf")
    # question = await medical_assistant.ask_question(question="Hi", type_="onboarding", thread_id=curr_user_session)
    question = await medical_assistant.ask_question(question="i am felling low in energy", type_="health_question", thread_id=curr_user_session, user_id="685a4a48416646735d014016", db_conn=None)
    
    
    print(question)


if __name__ == "__main__":
    # message = TwilioMessage(message="I am having intense pain in chest with headache", mobile_number="+923067494083")
    # response = asyncio.run(handle_ask_question(message, "685a4a48416646735d014016","685a9d37768c2234233fffe0"))
    # print(response)

    asyncio.run(tester())
