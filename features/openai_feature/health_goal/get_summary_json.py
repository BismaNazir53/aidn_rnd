import asyncio
import io
import os
import json
import sys
from pathlib import Path
from typing import Literal
import traceback

try:
    from models.response import Response
    from logging_config import logger
    from features.openai_feature import client
    from features.openai_feature import Prompts
    from features.openai_feature.blood_assistant.bloodflow_assistant import get_assistant_id

except ImportError:
    # for single file run
    # root path of the project
    project_root = Path().resolve()
    sys.path.append(str(project_root))
    from logging_config import logger
    from models.response import Response
    from features.openai_feature import client
    from features.openai_feature import Prompts
    from features.openai_feature.blood_assistant.bloodflow_assistant import get_assistant_id


async def get_json_summary(thread_id: str):
    logger.info("Getting the summary of user's health goal")
    try:
        # Get assistant ID
        assistant_id_response: Response = await get_assistant_id()
        if not assistant_id_response.success:
            return Response(message="Assistant ID not found")

        assistant_id = assistant_id_response.data["assistant_id"]

        # Step 1: Ask for user context
        summary_prompt = "Return the health goal summary **json** format with no extra information"

        # Send the prompt
        await asyncio.to_thread(
            client.beta.threads.messages.create,
            thread_id=thread_id,
            role="user",
            content=summary_prompt,
        )

        run = await asyncio.to_thread(
            client.beta.threads.runs.create,
            thread_id=thread_id,
            assistant_id=assistant_id,
        )

        while run.status in ["queued", "in_progress"]:
            await asyncio.sleep(1)
            run = await asyncio.to_thread(
                client.beta.threads.runs.retrieve,
                thread_id=thread_id,
                run_id=run.id,
            )

        if run.status == "completed":
            # Get latest assistant reply
            messages = await asyncio.to_thread(
                client.beta.threads.messages.list,
                thread_id=thread_id,
                order="desc",
                limit=5
            )
            for msg in messages.data:
                if msg.role == "assistant":
                    response_text = msg.content[0].text.value
                    # json parsing
                    try:
                        temp_text = response_text.replace("```json", "")
                        temp_text = temp_text.replace("```", "")
                        response_text = json.loads(temp_text)
                    except Exception as e:
                        response_text = {"raw_summary": response_text}

                    return Response(data={"assistant_response": response_text}, success=1)

            return Response(data={"assistant_response": "No assistant reply found."}, success=0)

        else:
            return Response(message=f"Run failed with status: {run.status}", success=0)

    except Exception as e:
        logger.error(f"Error while processing context of the user: {e}")
        return Response(message=f"Error while processing: {e}\n{traceback.format_exc()}", success=0)


################################## tester ###########################################
async def tester():
    # thread_id_resp = await create_thread("blood_test")
    # thread_id_resp = await create_thread("blood_test")
    # thread_id = thread_id_resp.data["thread_id"]
    thread_id = "thread_6RJEXWMS3zwRn0bXsPRiHvpO"
    logger.info(f"thread_id: {thread_id}")
    response = ""

    response = await get_json_summary(thread_id)
    logger.info(response)


# Example usage
if __name__ == "__main__":
    asyncio.run(tester())