from pathlib import Path
import json
import sys
import aiofiles
from models.response import Response
import asyncio
from logging_config import logger
from features.openai_feature import client

try:
    from db import get_db_conn
except ImportError:

    project_root = Path().resolve()
    sys.path.append(str(project_root))
    from db import get_db_conn

BASE_DIR = Path(__file__).parent    


async def delete_thread(thread_id: str) -> Response:
    logger.info(f"Deleting thread {thread_id}")

    try:
        await asyncio.to_thread(client.beta.threads.delete, thread_id)
        logger.info(f"Deleted thread with ID: {thread_id}")
    
        return Response(success=1, data={"thread_id": thread_id}, message="Thread deleted successfully.")
    
    except Exception as e:
        logger.error(f"Error deleting thread: {e}")
        return Response(success=0, message=f"Error: {e}", error_code="DELETE_THREAD_FAILED")


# async def create_thread(type_: str):

#     thread = client.beta.threads.create()
#     logger.info(f"Thread created: {thread.id} for {type_}")
#     return Response(data={"thread_id": thread.id}, success=1)


async def create_thread(type_: str, user_info: str | None = None) -> Response:
    logger.info(f"Creating new thread for OpenAI assistant")

    try:
        thread = await asyncio.to_thread(client.beta.threads.create)
        thread_id = thread.id

        if user_info:
            # Save user info as a message
            user_info_message = json.dumps(user_info, indent=2)

            client.beta.threads.messages.create(
                thread_id=thread_id,
                role="user",
                content=f"User Info:\n{user_info_message}"
            )
            logger.info(f"Stored user info in thread {thread_id}")
        
        # Read additional instructions
        if type_.lower() == "onboarding":
            # file_path = BASE_DIR / "onboarding_flow.txt"
            db_conn = await get_db_conn()
            # Fetch general_rules and questions from MongoDB
            onboarding_data = await db_conn["onboarding_flow"].find_one({}, {"_id": 0, "rules": 1})
            general_rules = onboarding_data.get("rules", "") if onboarding_data else ""
            
            combined_content = f"{general_rules} "
            instructions_content = combined_content 
            # logger.info(f"Complete onbaording instructions: {instructions_content}")
            client.beta.threads.messages.create(
                thread_id=thread_id,
                role="user",
                content=f"Instructions for this flow:\n\n{instructions_content}"
            )
            logger.info(f"Saved instructions as message in thread {thread_id}")
            logger.info(f"Thread created: {thread.id} for {type_}")
            return Response(success=1, data={"thread_id": thread_id})
        elif type_.lower() == "simple":
            file_path = BASE_DIR / "simple_flow.txt"

        else:
            logger.info(f"No additional instructions are required for type '{type_}', thread created")
            return Response(success=1, data={"thread_id": thread_id})

        
        if file_path and file_path.exists():
            
            instructions_content = ""
             
                # instructions_content = await read_file(file_path)
            async with aiofiles.open(file_path, mode="r", encoding="utf-8") as f:
                instructions_content = await f.read()

            logger.info(f"Loaded additional instructions from {file_path.name}")
            
            # Save instructions as a message
            client.beta.threads.messages.create(
                thread_id=thread_id,
                role="user",
                content=f"Instructions for this flow:\n\n{instructions_content}"
            )
            logger.info(f"Saved instructions as message in thread {thread_id}")

        logger.info(f"Thread created: {thread.id} for {type_}")

        return Response(success=1, data={"thread_id": thread_id})
    
    except Exception as e:
        logger.error(f"Error while generating thread ID: {e}")
        return Response(message=f"Issue while generating thread ID: {e}")
