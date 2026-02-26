# test_aidn_console.py
import asyncio
import sys
from pathlib import Path

# Flexible imports so it works both inside/outside the package
try:
    from logging_config import logger
    from features.openai_feature import client
    from features.openai_feature.health_conversation_companion.health_conversation_companion import health_conversation_companion

except ImportError:
    project_root = Path().resolve()
    sys.path.append(str(project_root))
    from logging_config import logger
    from features.openai_feature import client
    from features.openai_feature.health_conversation_companion.health_conversation_companion import health_conversation_companion


async def main():
    # Create a fresh thread for this console session
    thread = await asyncio.to_thread(client.beta.threads.create)
    thread_id = thread.id
    logger.info(f"[TEST] Thread created: {thread_id}")

    print("=== AIDN by One5 Health– Health Conversation Console Test ===")
    # For proper integration, it will be taken from the db
    username = input("Enter username (first name is best): ").strip() or "User"
    print("Type your health/wellness message. Type 'ask aidn' to exit.\n")

    # We keep track of the last assistant message so we can pass it back as "system last message"
    last_system_message = "Breathe your way to energy! 🫁 Try the 4-4-4 breathing pattern: breathe in for 4 counts, hold for 4, breathe out for 4. Do this 4 times when you feel sluggish. Deep breathing increases oxygen to your brain and can instantly boost alertness. It's like giving your brain a shot of espresso, naturally! How often do you pay attention to your breathing? 💨"

    try:
        while True:
            user_text = input(f"{username}: ").strip()
            if not user_text:
                continue

            # Exit trigger
            if user_text.lower() == "ask aidn":
                print("AIDN: Returning to main menu. Take care!")
                break

            # Build the payload that satisfies your CONTEXT contract:
            #   1) system last message
            #   2) user's latest message
            #   3) username
            payload = (
                "CONTEXT BLOCK\n"
                f"System_Last_Message:\n{last_system_message}\n\n"
                f"Username:\n{username}\n\n"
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
    except KeyboardInterrupt:
        print("\n[TEST] Interrupted by user.")
    finally:
        # Optional: delete thread after test (comment out if you want to inspect in dashboard)
        try:
            await asyncio.to_thread(client.beta.threads.delete, thread_id)
            logger.info(f"[TEST] Deleted thread: {thread_id}")
        except Exception as e:
            logger.warning(f"[TEST] Could not delete thread {thread_id}: {e}")


if __name__ == "__main__":
    asyncio.run(main())
