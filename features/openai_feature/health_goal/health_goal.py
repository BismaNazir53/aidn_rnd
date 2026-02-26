import asyncio
import sys
from pathlib import Path
import traceback

try:
    from models.response import Response
    from logging_config import logger
    from features.openai_feature import client
    from features.openai_feature import Prompts
    from features.openai_feature.health_goal.assistant import create_or_load_assistant

except ImportError:
    # for single file run
    # root path of the project
    project_root = Path().resolve()
    sys.path.append(str(project_root))
    from logging_config import logger
    from models.response import Response
    from features.openai_feature import client
    from features.openai_feature import Prompts
    from features.openai_feature.health_goal.assistant import create_or_load_assistant


async def health_goal(thread_id: str, user_message: str):
    
    try:
        # Get assistant ID
        assistant_id_response: Response = await create_or_load_assistant()
        if not assistant_id_response.success:
            return Response(message="Assistant ID not found")

        assistant_id = assistant_id_response.data["assistant_id"]

        # Step 2: Submit the user's reply as a message
        await asyncio.to_thread(
            client.beta.threads.messages.create,
            thread_id=thread_id,
            role="user",
            content=user_message,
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
                    return Response(data={"assistant_response": response_text}, success=1)

            return Response(data={"assistant_response": "No assistant reply found."}, success=0)

        else:
            return Response(message=f"Run failed with status: {run.status}", success=0)

    except Exception as e:
        logger.error(f"Error while processing health goal: {e}\n{traceback.format_exc()}")
        return Response(message=f"Error while processing: {e}", success=0)


################################## tester ###########################################
async def tester():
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