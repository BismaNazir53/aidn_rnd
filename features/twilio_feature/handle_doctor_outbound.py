from logging_config import logger
from models.response import Response
from utils.store_new_message import store_new_message
from bson import ObjectId


async def handle_doctor_outbound(message, user_id, conversation_id, db_conn):
    """
    Handle doctor outbound messages in workflow.
    """

    try:
        # 1) Get most recent doctor message
        logger.info(f"[DOCTOR_OUTBOUND]: Fetching most recent doctor message for conversation {conversation_id}")

        last_doctor_message = await db_conn["messages"].find_one(
            {"conversation_id": conversation_id, "sender_role": "doctor"},
            projection={"sender_id": 1, "_id": 0},
            sort=[("timestamp", -1)],
        )

        receiver_id = (
            str(last_doctor_message["sender_id"])
            if last_doctor_message and last_doctor_message.get("sender_id")
            else "server"
        )
        logger.info(f"[DOCTOR_OUTBOUND]: Resolved receiver_id = {receiver_id}")

        # 2) Get most recent non-doctor_outbound message
        logger.info(f"[DOCTOR_OUTBOUND]: Fetching most recent non-doctor_outbound message")
        
        latest_non_doctor_message = await db_conn["messages"].find_one(
            {"conversation_id": conversation_id, "message_category": {"$ne": "doctor_outbound"}},
            projection={"message_category": 1, "text": 1, "message_type": 1, "timestamp": 1, "_id": 0},
            sort=[("timestamp", -1)],
        )

        normalized_category = (
            latest_non_doctor_message["message_category"]
            if latest_non_doctor_message and latest_non_doctor_message.get("message_category")
            else "menu"
        )
        logger.info(f"[DOCTOR_OUTBOUND]: Normalized category resolved = {normalized_category}")

        # 3) Update user last_message
        if latest_non_doctor_message:
            await db_conn["users"].update_one(
                {"_id": ObjectId(user_id)},
                {"$set": {
                    "last_message": {
                        "message": latest_non_doctor_message.get("text", ""),
                        "message_type": latest_non_doctor_message.get("message_type", ""),
                        "message_category": normalized_category,
                        "timestamp": latest_non_doctor_message.get("timestamp"),
                    }
                }}
            )
            logger.info(f"[DOCTOR_OUTBOUND]: Updated user {user_id} last_message")
        else:
            logger.info("[DOCTOR_OUTBOUND]: No non-doctor_outbound message found")

        # 4) Store the patient’s current message
        await store_new_message(
            sender_role="patient",
            receiver_id=receiver_id,
            msg_category="doctor_outbound",
            msg_type="question",
            msg=message,
            user_id=user_id,
            sender_id=user_id,
            conversation_id=conversation_id,
            db_conn=db_conn,
        )

        logger.info("[DOCTOR_OUTBOUND]: Stored patient message, returning success")
        return Response(message="", success="1")

    except Exception as e:
        logger.error(f"[DOCTOR_OUTBOUND]: Failed to handle doctor outbound. Error occurred - {e}")
        exception_response = Response(message=f"[DOCTOR_OUTBOUND]: Error occurred - {e}", error_code="")
        return exception_response
