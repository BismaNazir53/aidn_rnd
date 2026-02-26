import asyncio
import sys
from pathlib import Path
import traceback

try:
    from models.response import Response
    from logging_config import logger
    from features.openai_feature import client
    from features.openai_feature.health_conversation_companion.assistant import create_or_load_assistant

except ImportError:
    # for single file run
    # root path of the project
    project_root = Path().resolve()
    sys.path.append(str(project_root))

    from logging_config import logger
    from models.response import Response
    from features.openai_feature import client
    from features.openai_feature.health_conversation_companion.assistant import create_or_load_assistant


async def health_conversation_companion(thread_id: str, user_message: str):
    
    try:
        # Get assistant ID
        assistant_id_response: Response = await create_or_load_assistant()
        if not assistant_id_response.success:
            return Response(message="Assistant ID not found")

        assistant_id = assistant_id_response.data["assistant_id"]

        user_message = "You are a health assistant and you can only assist in health goals and health related question, Any irrelevant questions should be answered with a polite refusal and a nudge to talk about health. Always try to tie the conversation back to health goals and health related topics." + user_message + "\n\nPlease respond in a concise and helpful way."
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
            await asyncio.sleep(0.5)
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
        logger.error(f"Error while processing health coversation companion: {e}\n{traceback.format_exc()}")
        return Response(message=f"Error while processing: {e}", success=0)


async def tester():
    # Create a fresh thread for this console session
    # thread = await asyncio.to_thread(client.beta.threads.create)
    # thread_id = thread.id
    thread_id = "thread_vLbZ4uN1KPjzPo6nEjsptCFx"
    logger.info(f"[TEST] Thread created: {thread_id}")

    logger.info("=== AIDN – Health Conversation Console Test ===")
    # For proper integration, it will be taken from the db
    username = "nadeem"

    # We keep track of the last assistant message so we can pass it back as "system last message"
    last_system_message = "Breathe your way to energy! 🫁 Try the 4-4-4 breathing pattern: breathe in for 4 counts, hold for 4, breathe out for 4. Do this 4 times when you feel sluggish. Deep breathing increases oxygen to your brain and can instantly boost alertness. It's like giving your brain a shot of espresso, naturally! How often do you pay attention to your breathing? 💨"


    user_text = "I enjoy writing flutter app, kindly write code for a messaging app"
    try:
        payload = (
            # "CONTEXT BLOCK\n"
            # f"System_Last_Message:\n{last_system_message}\n\n"
            # f"Username:\n{username}\n\n"
            f"User_Message:\n{user_text}"
        )

        # Send payload to your conversation function
        resp = await health_conversation_companion(thread_id=thread_id, user_message=payload)

        if getattr(resp, "success", 0) == 1 and resp.data and "assistant_response" in resp.data:
            assistant_reply = resp.data["assistant_response"].strip()
            print(f"AIDN: {assistant_reply}")
            # Store as "system last message" for the next turn
            last_system_message = assistant_reply
        else:
            err = getattr(resp, "message", "Unknown error")
            print(f"[ERROR] {err}")
            # keep loop running so you can retry
    except Exception as e:
        logger.info(f"{e}")

    # finally:
    #     # Optional: delete thread after test (comment out if you want to inspect in dashboard)
    #     try:
    #         await asyncio.to_thread(client.beta.threads.delete, thread_id)
    #         logger.info(f"[TEST] Deleted thread: {thread_id}")
    #     except Exception as e:
    #         logger.warning(f"[TEST] Could not delete thread {thread_id}: {e}")


if __name__ == "__main__":

    asyncio.run(tester())



