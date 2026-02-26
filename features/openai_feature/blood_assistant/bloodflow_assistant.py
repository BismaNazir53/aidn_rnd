import asyncio
import os
import json
import sys
from pathlib import Path

try:
    from models.response import Response
    from logging_config import logger
    from features.openai_feature import client

except ImportError:
    # for single file run
    # root path of the project
    project_root = Path().resolve()
    sys.path.append(str(project_root))
    from logging_config import logger
    from models.response import Response
    from features.openai_feature import client


BASE_DIR = Path(__file__).parent
ASSISTANT_ID_FILE = BASE_DIR / "assistant_id.json"


async def get_assistant_id():
    if os.path.exists(ASSISTANT_ID_FILE):
        with open(ASSISTANT_ID_FILE, "r") as f:
            assistant_id =  json.load(f).get("assistant_id")
            return Response(success=1, data={"assistant_id": assistant_id})
        
    return Response(message="Assistant ID not found. Please create the assistant first.")


async def create_or_load_assistant():
    if os.path.exists(ASSISTANT_ID_FILE):
        with open(ASSISTANT_ID_FILE, "r") as f:
            assistant_id = json.load(f).get("assistant_id")
            if assistant_id:
                logger.info(f"Assistant loaded: {assistant_id}")
                # return assistant_id
                return Response(success=1, data={"assistant_id": assistant_id})
            

    logger.info("Creating new assistant...")

    try:
        prompt = (
            "You are AIDN by One5 Health, a professional medical assistant, who is expert in analyzing user's uploaded report data, "
            "answering the user's question related to their reports."
        )

        assistant = client.beta.assistants.create(
            name="Blood Report Analysis nano",
            instructions=prompt,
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
    response = await create_or_load_assistant()
    logger.info(response)


# Example usage
if __name__ == "__main__":
    asyncio.run(tester())