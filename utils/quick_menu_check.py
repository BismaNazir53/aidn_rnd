from motor.motor_asyncio import AsyncIOMotorDatabase
import sys
from pathlib import Path

try:

    from models.response import Response
    from logging_config import logger

except ImportError:
    project_root = Path().resolve()
    sys.path.append(str(project_root))
    from models.response import Response
    from logging_config import logger


async def quick_menu_existance_check(conversation_id: str, user_id: str, db_conn: AsyncIOMotorDatabase) -> Response:
    """
    Check if user asked for Ask AIDN menu in last message
    """
    logger.info(f"Checking if user asked for Ask AIDN menu")
    
    try:
        latest_messages = await (
            db_conn["messages"]
            .find(
                {"conversation_id": conversation_id, "sender_id": user_id, "sender_role": "doctor"},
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

