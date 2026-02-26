import sys
import traceback
from bson import ObjectId
from pathlib import Path
from typing import Literal

try:
    from models.response import Response
    from logging_config import logger
    from models.message import Message
    from models.user import LastMessage

except ImportError:
    # for single file run
    # root path of the project
    project_root = Path().resolve()
    sys.path.append(str(project_root))

    from models.response import Response
    from models.message import Message
    from logging_config import logger
    from models.user import LastMessage


async def store_new_message(conversation_id: str, 
                            msg_type: str,
                            msg_category: Literal["blood_test", "health_goal", "onboarding", "health_question", "menu", "daily_tips", "health_conversation_companion", "alerts", "doctor_outbound", "report_bug"], 
                            msg: str, 
                            sender_id: str, 
                            receiver_id: str, 
                            user_id: str, 
                            db_conn,
                            sender_role: str = "server", 
                            store_as_last: bool = False,
                            media_type: str = "text"):
    
    logger.info("storing message to DB")

    try:
        temp_msg = Message(sender_role=sender_role, conversation_id=conversation_id,
                           message_type=msg_type, text=msg, sender_id=sender_id, 
                           receiver_id=receiver_id, message_category=msg_category, media_type=media_type
                        )
        add_new_message = await db_conn["messages"].insert_one(temp_msg.model_dump())
        if not add_new_message.acknowledged:
            logger.warning(f"Issue while storing message to DB")
            return Response()

        if store_as_last:
            logger.info("storing last message to DB")
            last_message = LastMessage(message=msg, message_type=msg_type,
                                       message_category=msg_category, 
                                       media_type=media_type
                                    )
            # store it as last message in user document
            await db_conn["users"].update_one({"_id": ObjectId(user_id)},
                                        {"$set":{ "last_message": last_message.model_dump()}}
                                    )

        return Response(success=1)            
    except Exception as e:
        tb_str = traceback.format_exc()
        logger.error(f"Error: while storing new message to DB: {e}\n{tb_str}")
        return Response(message="Error: while storing new message to DB: {e}", error_code="1000")


if __name__ == "__main__":
    pass

