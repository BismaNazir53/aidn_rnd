import asyncio
import sys
from pathlib import Path
from time import time
import traceback
from fastapi.responses import Response as FastAPIResponse


try:
    from models.response import Response
    from logging_config import logger
    from utils.whatsapp_msgs import *
    from models.twilio import TwilioMessage
    from utils.store_new_message import store_new_message
    from models.user_threads import UserThread
    # from features.openai_feature.blood_assistant.bloodflow_assistant import create_thread
    from features.openai_feature.manage_thread import create_thread
    from features.twilio_feature.send_whatsapp_msg import send_whatsapp_msg_worker
    from features.openai_feature.health_goal.health_goal import health_goal


except ImportError:
    # for single file run
    # root path of the project
    project_root = Path().resolve()
    sys.path.append(str(project_root))

    from models.response import Response
    from logging_config import logger
    from utils.whatsapp_msgs import *
    from models.twilio import TwilioMessage
    from utils.store_new_message import store_new_message
    from models.user_threads import UserThread
    # from features.openai_feature.blood_assistant.bloodflow_assistant import create_thread
    from features.openai_feature.manage_thread import create_thread
    from features.twilio_feature.send_whatsapp_msg import send_whatsapp_msg_worker
    from features.openai_feature.health_goal.health_goal import health_goal


async def health_goal_menu_selection(curr_user: dict, conversation_id: str, curr_message: TwilioMessage, db_conn) -> Response:
    logger.info("Selecting health goal from menu")

    try:
        user_id = curr_user["_id"]
        
        # create/update blood_type thread
        logger.info("Creating/Updating thread for blood report menu")

        curr_thread: dict = await db_conn["threads"].find_one_and_update(
            {"user_id": user_id, "thread_type": "health_goal"},
            {"$set": {"updated_at": int(time() * 1000)}},
            projection={"thread_id": 1, "_id": 0}
        )
        user_thread = None
        if curr_thread:
            user_thread = curr_thread.get("thread_id")

        # if thread not found
        if curr_thread is None:
            logger.info("Creating new thread for blood report test type")
            user_thread_response: Response = await create_thread(type_="health_goal")
            if not user_thread_response.success:
                await store_new_message(conversation_id=conversation_id, msg=service_unavailable,
                    msg_type="question", msg_category="health_goal",
                    sender_id="server", sender_role="server",
                    receiver_id=user_id, user_id=user_id,
                    db_conn=db_conn,
                    store_as_last=True,
                )
                return Response(
                    success=1,
                    data={
                        "reply": FastAPIResponse(content=get_xml_response(service_unavailable), media_type="application/xml")
                    }
                )
            
            user_thread = user_thread_response.data["thread_id"]
            blood_test_thread_object = UserThread(user_id=user_id, thread_id=user_thread, thread_type="health_goal")
            await db_conn["threads"].insert_one(blood_test_thread_object.model_dump())
        
        user_name = curr_user.get("full_name", "") 
        health_goal_response: Response = await health_goal(user_thread, f"Start\nname: {user_name}")

        
        if not health_goal_response.success:
            await store_new_message(conversation_id=conversation_id, msg=service_unavailable,
                                msg_type="question", msg_category="health_goal",
                                sender_id="server", sender_role="server",
                                receiver_id=user_id, user_id=user_id,
                                db_conn=db_conn,
                                store_as_last=True,
                            )
            return Response(
                success=1,
                data={
                    "reply": FastAPIResponse(content=get_xml_response(service_unavailable), media_type="application/xml")
                }
            )

        assistant_response = health_goal_response.data["assistant_response"]
        
        asyncio.create_task(
            send_whatsapp_msg_worker(
                curr_message.mobile_number, f"{assistant_response}{quick_menu}",
                conversation_id=conversation_id, msg_type="question", 
                msg_category="health_goal", sender_id="server", 
                sender_role="server", receiver_id=user_id, 
                user_id=user_id, db_conn=db_conn,
                store_as_last=True,
            )
        )
        return Response(success=1)
  
    except Exception as e:
        exception_response = Response(message=f"Error while handling the menu response {e}", error_code="6")
        tb_str = traceback.format_exc()
        logger.error(f"{exception_response.message}--{exception_response.error_code}\n{tb_str}")
        return exception_response



#################################### file level testing #############################################
async def tester():

    # response = await upload_pdf_to_airtable(media_url="https://api.twilio.com/2010-04-01/Accounts/ACdc102c37053e60963c57e5f48c7db8d9/Messages/MMe68dac9f8f07cce146bd4250e5ef6fd1/Media/ME9318166f06d9c4b8d482e400cd952073")
    # print(response)
    # response = await get_binary_file("http://127.0.0.1:8000/files/sample_blood_report.pdf")


    # msg = TwilioMessage(message="", 
    #                     mobile_number="+923067494083",
    #                     media_content_type="application/pdf",
    #                     media_url="https://api.twilio.com/2010-04-01/Accounts/ACdc102c37053e60963c57e5f48c7db8d9/Messages/MM1e93b70cfd3426059a6f587042d4fcae/Media/ME03edbe9c125dc7731ba732ee32c76c88"
    #                     )
    # db_conn = await get_db_conn()
    # response = await handle_blood_test_analysis(
    #     user_id="686f914be607351d5b1ced56", 
    #     conversation_id="686f9154e607351d5b1ced57", 
    #     report_doc_id="687f43847c5e37d1f3ff4789", 
    #     db_conn=db_conn,
    #     mobile_number="+923067494083",
    # )
    # print(response)
    pass


if __name__ == "__main__":
    # message = TwilioMessage(message="I am having intense pain in chest with headache", mobile_number="+923067494083")
    # response = asyncio.run(handle_ask_question(message, "685a4a48416646735d014016","685a9d37768c2234233fffe0"))
    # print(response)

    asyncio.run(tester())