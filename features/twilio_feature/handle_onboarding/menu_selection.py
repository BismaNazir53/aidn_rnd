from pathlib import Path
import sys
import asyncio
from time import time
from fastapi.responses import Response as FastAPIResponse

try:
    from models.response import Response
    from logging_config import logger
    from utils.whatsapp_msgs import *
    from models.twilio import TwilioMessage
    from features.twilio_feature.send_whatsapp_msg import send_whatsapp_msg_worker
    from config import OpenAi
    from utils.store_new_message import store_new_message
    from features.openai_feature.onboarding_assistant import OnboardingAssistant
    from features.openai_feature.manage_thread import create_thread
    from models.user_threads import UserThread
    from .onboarding_utils import store_onboarding_question_answer_pair, parse_assistant_reply
    from .handle_onboarding import handle_onboarding


except ImportError:
    # for single file run
    # root path of the project
    project_root = Path().resolve()
    sys.path.append(str(project_root))

    from models.response import Response
    from logging_config import logger
    from utils.whatsapp_msgs import *
    from models.twilio import TwilioMessage
    from features.twilio_feature.send_whatsapp_msg import send_whatsapp_msg_worker
    from config import OpenAi
    from utils.store_new_message import store_new_message
    from features.openai_feature.onboarding_assistant import OnboardingAssistant
    from features.openai_feature.manage_thread import create_thread
    from models.user_threads import UserThread
    from .onboarding_utils import store_onboarding_question_answer_pair, parse_assistant_reply


async def onboarding_menu_selection(curr_user: dict, conversation_id: str, curr_message: TwilioMessage, db_conn) -> Response:
    logger.info("Handling onboarding menu selection")

    try:
        # if user is already onboarded, return menu without onboard option, as user can only onboard once
        if curr_user.get("on_boarded"):
            logger.info(f"User is already onboarded")
            return Response(success=1, data={"reply": FastAPIResponse(content=get_xml_response(f"You are already onboarded. Kindly choose from the options below.\n\n{menu_without_onboarding_string}"), media_type="application/xml")})
        
        user_id = curr_user.get("_id")
        user_id = str(user_id) if user_id else None
        user_thread = None
        welcome_message = '''You can type a *message* or send a *voice note* anytime.

Please make sure you reply to any questions I ask with a *single* text message or voice note'''

        asyncio.create_task(store_new_message(conversation_id=conversation_id, msg=welcome_message,
            msg_type="question", msg_category="onboarding",
            sender_id="server", sender_role="server",
            receiver_id=user_id, user_id=user_id,
            db_conn=db_conn,
            store_as_last=True,
        ))
        
        

        onboarding_assistant = OnboardingAssistant(OpenAi.api_key)
        await onboarding_assistant.load_or_create_assistant()
        
        await db_conn["onboarding"].delete_one({"user_id":user_id})
        await db_conn["threads"].delete_one({"user_id": user_id, "thread_type": "onboarding"})
        user_thread_response: Response = await onboarding_assistant.create_thread(type_="onboarding", user_info="")
        if not user_thread_response.success:
            return Response(
                success=1,
                data={
                    "reply": FastAPIResponse(content=get_xml_response(f"We are sorry for the inconvience, Our service is currently down, thanks!{quick_menu}"), media_type="application/xml")
                }
            )
        
        user_thread = user_thread_response.data["thread_id"]
        onboarding_thread_object = UserThread(user_id=user_id, thread_id=user_thread, thread_type="onboarding")
        await db_conn["threads"].insert_one(onboarding_thread_object.model_dump())            
            
        asyncio.create_task(
            send_whatsapp_msg_worker(
                curr_message.mobile_number,f"{welcome_message}",
                conversation_id=conversation_id,
                msg_type="question",
                msg_category="onboarding",
                sender_id="server",
                sender_role="server",
                receiver_id=user_id,
                user_id=user_id,
                store_as_last=True,
                db_conn=db_conn
            )

            
        )
        
            
        assistant_response: Response = await onboarding_assistant.ask_question(question="startonboarding", type_="onboarding", thread_id=user_thread, user_id=user_id, db_conn=db_conn)
        logger.info(f"Assistant response: {assistant_response}")
        if not assistant_response.success:
            logger.error(f"{assistant_response.message}---{assistant_response.error_code}")
            # Reply with standard message, in case GPT is raising issues
            await store_new_message(conversation_id=conversation_id, msg=service_unavailable,
                msg_type="question", msg_category="onboarding",
                sender_id="server", sender_role="server",
                receiver_id=user_id, user_id=user_id,
                db_conn=db_conn,
                store_as_last=True,
            )
            return Response(
                success=1, message=f"Error: {assistant_response.message}", error_code="ASK_QUESTION_FAILED"
            )
        question = assistant_response.data["reply"]
        logger.info(f"Full response: {question}")
        assistant_reply = await parse_assistant_reply(question)
        category = assistant_reply.get("category")
        label = assistant_reply.get("tag")
        question = assistant_reply.get("question")
        logger.info(f"Onboarding question: {question}")
        if not question:
            question = "Sorry I didn't understand that, can you please answer again."
        await store_onboarding_question_answer_pair(user_id=user_id, question=question, answer="", category=category, label=label, db_conn=db_conn)
        # send successful onboarding congrats to user with menu after sending recap
        # question_message = TwilioMessage(message=f"{question}{quick_menu}", mobile_number=curr_message.mobile_number)
        asyncio.create_task(
            send_whatsapp_msg_worker(
                curr_message.mobile_number, f"{question}",
                conversation_id=conversation_id,
                msg_type="question", msg_category="onboarding",
                sender_id="server", sender_role="server",
                receiver_id=user_id, user_id=user_id,
                store_as_last=True, db_conn=db_conn
            )
        )        
        return Response(success=1)
  
    except Exception as e:
        logger.error(f"Error while handling the menu response {e}")
        exception_response = Response(message=f"Error while handling the menu response {e}", error_code="6")
        # log exception to onboarding_logs collection
        await db_conn["onboarding_issues"].insert_one(exception_response.model_dump())
        return exception_response


#################################### file level testing #############################################
async def tester():
    onboarding_assistant = OnboardingAssistant(OpenAi.api_key)
    curr_user_session = "thread_JxUoYnEJOgjvNNhXRgX8JFu0"
    print(f"thread: {curr_user_session}")
    message = (
        "Summarize the onboarding conversation by returning a JSON array where each object includes:\n"
        "- \"question\": the question you asked without the options\n"
        "- \"label\": a short, descriptive label for the question\n"
        "- \"answer\": my answer, with numeric/index choices replaced by the full option text that was shown\n\n"
        "Format:\n"
        "[{\"question\": \"...\", \"label\": \"...\", \"answer\": \"...\"}]\n\n"
        "Only return valid JSON. Do not include any explanations, comments, or extra text."
    )

    question = await onboarding_assistant.ask_question(question=message, type_="onboarding", thread_id=curr_user_session, user_id="685a4a48416646735d014016", db_conn=None)
    print(question)


if __name__ == "__main__":
    # msg = TwilioMessage(message="yes", mobile_number="+923067494083")
    # # response = asyncio.run(reply_whatsapp_msg(msg))
    # response = asyncio.run(onboarding_menu_selection("hgakjhgajh", "fakjghannanbg", msg))
    # print(response)
    asyncio.run(tester())

    # # sample_json = '```json\n[\n    {"question": "What’s your name?", "answer": "Nadeem"},\n    {"question": "What’s the #1 thing you’d love to improve in your health right now?", "answer": "More energy"},\n    {"question": "What best describes how you currently eat?", "answer": "Omnivore"},\n    {"question": "How active would you say you are most days?", "answer": "I move a little, but not consistently"},\n    {"question": "Do you have a rough idea of how many calories you burn a day?", "answer": "I don’t track it"},\n    {"question": "What’s been feeling hard about your health lately?", "answer": "Afternoon crashes"},\n    {"first_name": "Nadeem", "last_name": ""}\n]\n```'
    # sample_json = sample_json.replace("```json", "")
    # sample_json = sample_json.replace("```", "")
    # json_data = json.loads(sample_json)


    # for row in json_data:
    #     if row.get("first_name"):
    #         logger.info(f"{row.get("first_name")} {row.get("last_name")}")
