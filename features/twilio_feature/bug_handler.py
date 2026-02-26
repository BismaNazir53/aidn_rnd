# bug_handler.py
from pathlib import Path
import sys


try:
    from utils.save_report_bug import save_report_bug
    from logging_config import logger
    from models.twilio import TwilioMessage
    from db import get_db_conn
    from features.twilio_feature.send_whatsapp_msg import send_whatsapp_msg_worker
    from utils.get_conversation_id import get_conversation_id
    from models.response import Response
    from utils.store_new_message import store_new_message

except ImportError:
    project_root = Path().resolve()
    sys.path.append(str(project_root))
    from utils.save_report_bug import save_report_bug
    from logging_config import logger
    from models.twilio import TwilioMessage
    from db import get_db_conn
    from features.twilio_feature.send_whatsapp_msg import send_whatsapp_msg_worker
    from utils.get_conversation_id import get_conversation_id
    from models.response import Response
    from utils.store_new_message import store_new_message
    

ACK_TEXT = (
    "Thanks a ton for spotting this! 🌟\n\n"
    "Your keen eye really helps us improve the beta 🐛💛\n\n"
    "Our team will look into it, and they might reach out for more details 📝\n\n"
    "We truly appreciate your support 🙌🚀"
)

async def bug_handler(msg: TwilioMessage) -> Response:

    try:
        # 1) DB connection
        db_conn = await get_db_conn()

        # 2) Resolve existing user
        user_doc = await db_conn["users"].find_one({"mobile_number": msg.mobile_number}, {"_id": 1})
        if not user_doc:
            logger.info(f"[report_bug] No user found for mobile={msg.mobile_number}; exiting without insert.")
            return Response(message="User not found.")

        user_id = str(user_doc["_id"])

        # 3) Save bug row (pass resolved user_id so no extra lookup)
        bug_save_response = await save_report_bug(
            mobile_number=msg.mobile_number,
            user_id=user_id,
            message_text=msg.message,
            db_conn=db_conn
        )
        if not bug_save_response.success:
            logger.warning(f"[report_bug] save failed for {msg.mobile_number}: "
                           f"{bug_save_response.message} ({bug_save_response.error_code})")

        # 4) Get conversation id (if helper fails, exit)
        conv_resp: Response = await get_conversation_id(user_id, db_conn)
        if not conv_resp.success:
            logger.info("[report_bug] No previous conversation found for user.")
            return conv_resp
        
        conversation_id = conv_resp.data["conversation_id"]

                # 5) Store inbound 'report bug' message (patient → server); DO NOT update users.last_message
        await store_new_message(
            conversation_id=conversation_id,
            msg_type="question",
            msg_category="report_bug",
            msg=msg.message,
            sender_id=user_id,
            receiver_id="server",
            user_id=user_id,
            db_conn=db_conn,
            sender_role="patient",
            store_as_last=False
        )

        # 6) Send acknowledgement (auto-stored by send_whatsapp_msg_worker)
        await send_whatsapp_msg_worker(
            msg.mobile_number,
            ACK_TEXT,
            conversation_id=conversation_id,
            msg_type="answer",
            msg_category="report_bug",
            sender_id="server",
            sender_role="server",
            receiver_id=user_id,
            user_id=user_id,
            db_conn=db_conn,
            store_as_last=False
        )

        return Response(success=1, message="Bug report saved, inbound message stored, and acknowledgement sent.")
        
    except Exception as e:
        logger.error(f"[report_bug] handler error for {msg.mobile_number}: {e}")
        return Response(message=f"Bug handler error: {e}")
        
