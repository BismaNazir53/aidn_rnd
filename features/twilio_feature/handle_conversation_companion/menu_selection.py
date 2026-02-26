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
    from features.openai_feature.manage_thread import create_thread
    from features.twilio_feature.send_whatsapp_msg import send_whatsapp_msg_worker
    from features.openai_feature.health_conversation_companion.health_conversation_companion import health_conversation_companion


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
    from features.openai_feature.manage_thread import create_thread
    from features.twilio_feature.send_whatsapp_msg import send_whatsapp_msg_worker
    from features.openai_feature.health_conversation_companion.health_conversation_companion import health_conversation_companion


async def health_companion_menu_selection(curr_user: dict, conversation_id: str, curr_message: TwilioMessage, db_conn) -> Response:
    logger.info("Selecting health goal from menu")

    try:
        user_id = curr_user["_id"]
        
        # create/update blood_type thread
        logger.info("Creating/Updating thread for blood report menu")

        curr_thread: dict = await db_conn["threads"].find_one_and_update(
            {"user_id": user_id, "thread_type": "health_conversation_companion"},
            {"$set": {"updated_at": int(time() * 1000)}},
            projection={"thread_id": 1, "_id": 0}
        )
        
        user_thread = curr_thread.get("thread_id") if curr_thread else None

        if curr_thread is None or not user_thread:
            logger.info("Creating new thread for health conversation companion type")
            user_thread_response: Response = await create_thread(type_="health_conversation_companion")
            if not user_thread_response.success:
                return Response(
                    success=1,
                    data={
                        "reply": FastAPIResponse(content=get_xml_response(f"We are sorry for the inconvience, Our service is currently down, thanks!{quick_menu}"), media_type="application/xml")
                    }
                )


            user_thread = user_thread_response.data["thread_id"]
            blood_test_thread_object = UserThread(user_id=user_id, thread_id=user_thread, thread_type="health_conversation_companion")
            await db_conn["threads"].insert_one(blood_test_thread_object.model_dump())

        username = (curr_user.get("full_name") or "").strip()
        # if curr_user.get("last_name"):
        #     username = f"{username} {curr_user.get('last_name')}".strip()
        username = username or "User"

        payload = (
            "CONTEXT BLOCK\n"
            "System_Last_Message:\nNone\n\n"
            f"Username:\n{username}\n\n"
            "User_Message:\nStart"
        )

        health_goal_response: Response = await health_conversation_companion(user_thread, payload)

        
        if not health_goal_response.success:
            await store_new_message(conversation_id=conversation_id, msg=service_unavailable,
                                msg_type="question", msg_category="health_conversation_companion",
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
                msg_category="health_conversation_companion", sender_id="server", 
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

