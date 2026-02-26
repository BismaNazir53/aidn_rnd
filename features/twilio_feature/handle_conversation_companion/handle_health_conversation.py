import asyncio
import sys
from pathlib import Path
from time import time
import traceback
from fastapi.responses import Response as FastAPIResponse
from motor.motor_asyncio import AsyncIOMotorDatabase
# from db import get_db_conn
try:
    from models.response import Response
    from logging_config import logger
    from utils.whatsapp_msgs import *
    from models.twilio import TwilioMessage
    from utils.store_new_message import store_new_message
    from features.twilio_feature.send_whatsapp_msg import send_whatsapp_msg_worker
    from features.openai_feature.health_conversation_companion.health_conversation_companion import health_conversation_companion
    
except ImportError:
    # for single file run
    project_root = Path().resolve()
    sys.path.append(str(project_root))

    from models.response import Response
    from logging_config import logger
    from utils.whatsapp_msgs import *
    from models.twilio import TwilioMessage
    from utils.store_new_message import store_new_message
    from features.twilio_feature.send_whatsapp_msg import send_whatsapp_msg_worker
    from features.openai_feature.health_conversation_companion.health_conversation_companion import health_conversation_companion
    
async def quick_menu_existance_check(conversation_id: str, db_conn: AsyncIOMotorDatabase) -> Response:
    """
    Check if user asked for Ask AIDN menu in last message
    """
    logger.info(f"Checking if user asked for Ask AIDN menu")
    
    try:
        latest_messages = await (
            db_conn["messages"]
            .find(
                {"conversation_id": conversation_id, "sender_id": "server"},
                {"text": 1, "timestamp": 1}
            )
            .sort("timestamp", -1)
            .limit(4)
            .to_list(length=4)
        )

        for msg in latest_messages:
            logger.info(f"Latest message text: {msg.get('text', '')}")
            if "feel free to type *ask aidn*" in (msg.get("text", "").lower()):
                logger.info("Found 'feel free to type ask aidn' in latest messages.")
                return Response(success=1, data={"ask_aidn_exists": True})

        ask_aidn_exists = False
        logger.info(f"Ask AIDN menu existence: {ask_aidn_exists}")
        return Response(success=1, data={"ask_aidn_exists": ask_aidn_exists})
    except Exception as e:
        exception_response = Response(message=f"Error checking if user asked for Ask AIDN menu: {e}")
        logger.error(f"Error checking if user asked for Ask AIDN menu: {e}")
        return exception_response


async def handle_health_conversation(curr_msg: TwilioMessage, conversation_id: str, curr_user: dict, db_conn: AsyncIOMotorDatabase):



    logger.info(f"Handling health conversation")

    try:
        user_id = curr_user["_id"]

        # Build username
        username = curr_user.get("full_name", "").strip()
        # if curr_user.get("last_name"):
        #     username = f"{username} {curr_user.get('last_name')}".strip()
        username = username or "User"

        # Ensure a thread exists (create if missing)
        logger.info("Creating/Updating thread for health conversation")
        
        curr_thread: dict = await db_conn["threads"].find_one_and_update(
            {"user_id": user_id, "thread_type": "health_conversation_companion"},
            {"$set": {"updated_at": int(time() * 1000)}},
            projection={"thread_id": 1, "_id": 0},
            return_document=True  # keeps existing behavior
        )
        
        user_thread = curr_thread.get("thread_id") if curr_thread else None

        if not user_thread:
            # Create thread; if it fails, show service unavailable (minimal change)
            try:
                from features.openai_feature import client
                thread = await asyncio.to_thread(client.beta.threads.create)
                if not thread or not getattr(thread, "id", None):
                    raise RuntimeError("Assistant thread creation returned no id")

                user_thread = thread.id
                await db_conn["threads"].insert_one({
                    "user_id": user_id,
                    "thread_id": user_thread,
                    "thread_type": "health_conversation_companion",
                    "created_at": int(time() * 1000),
                    "updated_at": int(time() * 1000),
                })
                logger.info(f"[THREAD] New health_conversation_companion thread created: {user_thread}")
            except Exception as e:
                logger.error(f"Failed to create health_conversation_companion thread: {e}")
                await store_new_message(
                    conversation_id=conversation_id, msg=service_unavailable,
                    msg_type="question", msg_category="health_conversation_companion",
                    sender_id="server", sender_role="server",
                    receiver_id=user_id, user_id=user_id,
                    db_conn=db_conn, store_as_last=True
                )
                return Response(
                    success=1,
                    data={"reply": FastAPIResponse(content=get_xml_response(service_unavailable), media_type="application/xml")}
                )

        # --- Use last message directly from curr_user (no extra DB read) ---
        last_msg_doc = curr_user.get("last_message") or {}
        last_cat = (last_msg_doc.get("message_category") or "none").lower().strip()
        last_text = last_msg_doc.get("message") or "None"

        if last_cat in {"daily_tips", "health_conversation_companion", "menu"}:
            system_last = last_text
        else:
            system_last = "None"
        # --- end change ---

        # Build the context block payload
        payload = (
            "CONTEXT BLOCK\n"
            f"System_Last_Message:\n{system_last}\n\n"
            f"Username:\n{username}\n\n"
            f"User_Message:\n{curr_msg.message}"
        )

        # Send to AIDN companion
        health_conversation_response: Response = await health_conversation_companion(user_thread, payload)
        if not health_conversation_response.success:
            await store_new_message(conversation_id=conversation_id, msg=service_unavailable,
                msg_type="question", msg_category="health_conversation_companion",
                sender_id="server", sender_role="server",
                receiver_id=user_id, user_id=user_id,
                db_conn=db_conn, store_as_last=True)
            return Response(
                success=1,
                data={"reply": FastAPIResponse(content=get_xml_response(service_unavailable), media_type="application/xml")}
            )

        assistant_response = health_conversation_response.data["assistant_response"]

        ask_aidn_check = await quick_menu_existance_check(conversation_id, db_conn)
        if ask_aidn_check.success and not ask_aidn_check.data.get("ask_aidn_exists", False):  
            logger.info("Appending quick menu to assistant response")
            assistant_response += quick_menu
        asyncio.create_task(
            send_whatsapp_msg_worker(
                curr_msg.mobile_number, f"{assistant_response}",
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