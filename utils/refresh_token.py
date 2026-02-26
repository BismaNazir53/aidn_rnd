import asyncio
import sys
from pathlib import Path
from time import time
from bson import ObjectId

try:
    from models.response import Response
    from logging_config import logger
    from db import get_db_conn
    from utils.whatsapp_msgs import *
    from features.openai_feature.manage_thread import delete_thread, create_thread

    
except ImportError:
    # for single file run
    # root path of the project
    project_root = Path().resolve()
    sys.path.append(str(project_root))

    from models.response import Response
    from logging_config import logger
    from utils.whatsapp_msgs import *
    from features.openai_feature.manage_thread import delete_thread, create_thread
    from db import get_db_conn


async def refresh_token(thread_obj_id: str, thread_id: str, thread_type: str, db_conn) -> Response:
    
    logger.info(f"Refreshing the thread token for id: {thread_obj_id}")

    try:
        logger.info(f"Deleting old thread: {thread_id}")
        # delete old thread
        await delete_thread(thread_id)

        logger.info(f"Creating new thread for: {thread_type}")        
        new_thread_response: Response = await create_thread(type_=thread_type)
            
        new_thread = new_thread_response.data["thread_id"]
        # thread id will remain same, as it is build using user_id
        await db_conn["threads"].update_one(
            {"_id": thread_obj_id}, 
            {
                "$set": 
                {
                    "thread_id": new_thread,
                    "updated_at": int(time() * 1000)
                }
            }
        )
                
        return Response(success=1)
        
    except Exception as e:
        logger.error(f"Error refreshing the token: {e}")
        return Response(message=f"Error refreshing the token: {e}")


#################################### file level testing #############################################
async def tester():

    db_conn = await get_db_conn()
    response = await refresh_token(ObjectId("68a55573ccd889fcaa8189fb"), "thread_RqaE2uJRdZMOaOk945W6aVfL", "blood_test", db_conn)
    print(response)


if __name__ == "__main__":
    asyncio.run(tester())