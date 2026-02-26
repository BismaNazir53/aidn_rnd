from pathlib import Path
import sys
from time import time as curr_time
import traceback
from bson import ObjectId


try:
    from logging_config import logger

except ImportError:
    # for single file run
    project_root = Path().resolve()
    sys.path.append(str(project_root))

    from logging_config import logger

async def store_new_message(
        conversation_id: str, 
        msg_type: str,
        msg_category: str, 
        msg: str, 
        sender_id: str, 
        receiver_id: str, 
        user_id: str, 
        db_conn,
        sender_role: str = "server",
        store_as_last: bool = False,
        media_type: str = "text"
    ):
    
    logger.info("storing message to DB")

    try:
        new_msg = {
            "sender_role": sender_role, 
            "conversation_id": conversation_id,
            "message_type": msg_type, 
            "text": msg, 
            "sender_id": sender_id, 
            "receiver_id": receiver_id, 
            "message_category": msg_category,
            "media_type": media_type,
            "timestamp": int(curr_time() * 1000)
        }

        add_new_message = await db_conn["messages"].insert_one(new_msg)
        
        if not add_new_message.acknowledged:
            logger.warning(f"Issue while storing message to DB")

        if store_as_last:
            logger.info("storing last message to DB")

            last_message = {
                "message": msg, 
                "message_type": msg_type,
                "message_category": msg_category,
                "media_type": media_type,
                "timestamp": int(curr_time() * 1000)
            }

            # store it as last message in user document
            await db_conn["users"].update_one({"_id": ObjectId(user_id)},
                                        {"$set":{ "last_message": last_message}}
                                    )

        return
           
    except Exception as e:
        tb_str = traceback.format_exc()
        logger.error(f"Error: while storing new message to DB: {e}\n{tb_str}")
        return 