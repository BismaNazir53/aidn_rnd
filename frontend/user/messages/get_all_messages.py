import math
from pathlib import Path
import sys
import asyncio
from fastapi.responses import JSONResponse


try:
    from models.response import Response
    from db import get_db_conn
    from logging_config import logger


except ImportError:
    # for single file run
    # root path of the project
    project_root = Path().resolve()
    sys.path.append(str(project_root))

    from models.response import Response
    from db import get_db_conn
    from logging_config import logger


file_error_code = "GET_MSGS"


async def get_all_messages_function_worker(mobile_num: str, page: int) -> Response:

    logger.info(f"Getting user's message history")

    try:
        db_conn = await get_db_conn()

        user = await db_conn["users"].find_one({"mobile_number": mobile_num},{"_id": 1})
        if not user:
            return Response(message=f"No user found for mobile number: {mobile_num}")
             
        user_id = str(user.get("_id"))
        curr_conversation = await db_conn["conversations"].find_one({"user_id": user_id}, {"_id"})
        if not curr_conversation:
            return Response(message=f"No conversation found for mobile number: {mobile_num}")
            
        conversation_id = str(curr_conversation.get("_id"))
        chunk = 20
        # skip = chunk * page
        skip_count = (page - 1) * chunk
        if skip_count < 0:
            skip_count = 0

        user_messages = await db_conn["messages"].find(
                    {"conversation_id": conversation_id},
                    {"_id": 0, "sender_role": 1, "message_type": 1, "text": 1, "timestamp": 1},
                ).sort("timestamp", -1).skip(skip_count).limit(chunk).to_list(length=None)
        
        logger.info(f"{len(user_messages)} messages found for user: {mobile_num}")
        return Response(success=1, data={"messages": user_messages})
            
    except Exception as e:
        logger.error(f"Error while getting user's message histtory")
        return Response(message=f"Error while getting user's message histtory")


async def get_all_messages_function(mobile_num: str, page: int) -> JSONResponse:

    logger.info(f"Getting user's message history")

    try:
        messages_response: Response = await get_all_messages_function_worker(mobile_num, page)
        status_code = 200 if messages_response.success else 400
        return JSONResponse(content=messages_response.model_dump(), status_code=status_code)

    except Exception as e:
        logger.error(f"Error while working on getting all messages: {e}")
        return JSONResponse(content=messages_response.model_dump(), status_code=500)


if __name__ == "__main__":
    response = asyncio.run(get_all_messages_function("+923180464326", 1))
    print(response.status_code)
    print(response.body)
