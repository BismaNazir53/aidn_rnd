import asyncio
import sys
from pathlib import Path
import traceback

try:
    from models.response import Response
    from logging_config import logger
    from features.openai_feature import client
    from features.openai_feature.blood_assistant.bloodflow_assistant import get_assistant_id

except ImportError:
    # for single file run
    # root path of the project
    project_root = Path().resolve()
    sys.path.append(str(project_root))

    from logging_config import logger
    from models.response import Response
    from features.openai_feature import client
    from features.openai_feature.blood_assistant.bloodflow_assistant import get_assistant_id


async def handle_context(thread_id: str, user_message: str):
    """
    1. Ask user for context (age, supplements, goals, mood).
    2. Accept their response and validate it.
    3. If valid, confirm receipt and trigger next step.
    """
    
    try:
        # Get assistant ID
        assistant_id_response: Response = await get_assistant_id()
        if not assistant_id_response.success:
            return Response(message="Assistant ID not found")

        assistant_id = assistant_id_response.data["assistant_id"]

        # Step 1: Ask for user context
        context_prompt = (
            "I’ve reviewed your results, and I’d love to provide insights that are as personalized and helpful as possible. 📊\n\n"
            "To do that, I have a few quick questions — but please know that **every question is completely optional**, and you can skip any that don’t feel relevant or comfortable to answer:\n\n"
            "1️⃣ May I ask your age? (This helps me interpret your results more accurately.)\n"
            "2️⃣ Are you currently taking any medications or supplements?\n"
            "3️⃣ Do you have any specific health goals or concerns you're focusing on?\n"
            "4️⃣ How have you been feeling lately — energy, sleep, mood, anything you'd like to share?\n\n"
            "You can answer whichever questions you’d like, in any order — or just share what feels most important to you. 💬"
        )

        # Send the prompt
        await asyncio.to_thread(
            client.beta.threads.messages.create,
            thread_id=thread_id,
            role="user",
            content=context_prompt,
        )

        # Step 2: Submit the user's reply as a message
        await asyncio.to_thread(
            client.beta.threads.messages.create,
            thread_id=thread_id,
            role="user",
            content=user_message,
        )

        # Step 3: Ask assistant to analyze and validate user response
        validation_prompt = (
            "You just received a user's message containing personal context.\n\n"
            "Please extract and validate the following details if available:\n"
            "- Age (number)\n"
            "- Any medications or supplements\n"
            "- Main health goals or concerns\n"
            "- How they're feeling (energy, sleep, mood)\n\n"
            "If these are all reasonably present, respond with a clear, warm confirmation message in this format:\n\n"
            "Perfect! Let me make sure I have everything:\n\n"
            "✅ Your [Lab Name] results from [Date]\n"
            "✅ Age: [X]\n"
            "✅ Current supplements: [List]\n"
            "✅ Main focus: [User's goal]\n\n"
            "This gives me everything I need to create your personalized report!\n\n"
            "Starting my analysis now... 🔍"
        )

        await asyncio.to_thread(
            client.beta.threads.messages.create,
            thread_id=thread_id,
            role="user",
            content=validation_prompt,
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
        logger.error(f"Error while processing context of the user: {e}")
        return Response(message=f"Error while processing: {e}\n{traceback.format_exc()}", success=0)


################################## tester ###########################################
async def tester():
    thread_id = "thread_Wxtl0AWm3vKCv6iY6LFjAvL1"
    logger.info(f"thread_id: {thread_id}")
    response = ""
    logger.info(response)


# Example usage
if __name__ == "__main__":
    asyncio.run(tester())