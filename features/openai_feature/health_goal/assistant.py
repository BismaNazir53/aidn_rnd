import asyncio
import os
import json
import sys
from pathlib import Path

try:
    from models.response import Response
    from logging_config import logger
    from features.openai_feature import client
    from .instructions import health_goal_instructions

except ImportError:
    # for single file run
    # root path of the project
    project_root = Path().resolve()
    sys.path.append(str(project_root))
    from logging_config import logger
    from models.response import Response
    from features.openai_feature import client
    from instructions import health_goal_instructions


BASE_DIR = Path(__file__).parent

ASSISTANT_ID_FILE = BASE_DIR / "assistant_id.json"


async def create_or_load_assistant():
    if os.path.exists(ASSISTANT_ID_FILE):
        with open(ASSISTANT_ID_FILE, "r") as f:
            assistant_id = json.load(f).get("assistant_id")
            if assistant_id:
                logger.info(f"Assistant loaded: {assistant_id}")
                return Response(success=1, data={"assistant_id": assistant_id})
            

    logger.info("Creating new assistant for health goal")

    instructions = f"Given the system instructions, act as a health goal bot for asking patients about their health goals.---{health_goal_instructions}"

    try:

        assistant = client.beta.assistants.create(
            name="AIDN by One5 Health, Health Goal Assistant",
            instructions=instructions,
            # tools=[{"type": "code_interpreter"}],
            model="gpt-4o"
        )
        logger.info(f"Assistant created: {assistant.id}")

        with open(ASSISTANT_ID_FILE, "w") as f:
            logger.info("Writing new assistant id to file")
            json.dump({"assistant_id": assistant.id}, f)

        return Response(success=1, data={"assistant_id": assistant.id})
    
    except Exception as e:
        logger.error(f"Error while load/creating assistant: {e}")
        return Response(message=f"Error while load/creating assistant: {e}")
    

################################## tester ###########################################
async def tester():
    await create_or_load_assistant()
    # thread_id_resp = await create_thread("blood_test")
    # thread_id_resp = await create_thread("blood_test")
    # thread_id = thread_id_resp.data["thread_id"]
    thread_id = "thread_Wxtl0AWm3vKCv6iY6LFjAvL1"
    logger.info(f"thread_id: {thread_id}")
    response = ""

    # local_path = BASE_DIR / "sample_blood_report.pdf"
    # with open(local_path, "rb") as f:
    #     bytes_file = f.read()
    #     response = await upload_file(thread_id, [{"data": bytes_file, "filename": "sample_blood_report.pdf"}])
    #     logger.info(f"{response}")

    # user_response = "age 25"
    # response = await handle_context(thread_id, user_response)
    # response = await handle_analysis(thread_id)
    # response = await handle_ongoing_support(thread_id, "5")
    logger.info(response)

    # clean threads/ delete
    # thread_id = "thread_b479YOPQ8UPxbYA8iojv4Ps5"
    # await asyncio.to_thread(client.beta.threads.delete, thread_id)
    # logger.info(f"Deleted thread with ID: {thread_id}")


# Example usage
if __name__ == "__main__":
    asyncio.run(tester())