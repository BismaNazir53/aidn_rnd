"""
Handle and forward user's response to menu selection
"""

from pathlib import Path
import sys
import asyncio
from fastapi.responses import Response as FastAPIResponse
import traceback
from bson import ObjectId
try:
    from models.response import Response
    from logging_config import logger
    from utils.whatsapp_msgs import *
    from utils.store_new_message import store_new_message
    from models.twilio import TwilioMessage
    from .handle_onboarding.menu_selection import onboarding_menu_selection
    from .handle_ask_question.menu_selection import ask_question_menu_selection
    from .handle_blood_report.menu_selection import blood_test_menu_selection
    from .handle_health_goal.menu_selection import health_goal_menu_selection
    from .handle_conversation_companion.handle_health_conversation import handle_health_conversation

except ImportError:
    # for single file run
    project_root = Path().resolve()
    sys.path.append(str(project_root))

    from models.response import Response
    from logging_config import logger
    from utils.whatsapp_msgs import *
    from models.twilio import TwilioMessage
    from utils.store_new_message import store_new_message
    from handle_blood_report.menu_selection import blood_test_menu_selection
    from handle_onboarding.menu_selection import onboarding_menu_selection
    from handle_health_goal.menu_selection import health_goal_menu_selection
    from handle_ask_question.menu_selection import ask_question_menu_selection
    from handle_conversation_companion.handle_health_conversation import handle_health_conversation


async def handle_menu_reply(curr_user: dict, conversation_id: str, curr_message: TwilioMessage, db_conn) -> Response:
    """
    Handle user's answer in response to menu
    """
    logger.info(f"Handling menu selection: user input = {curr_message.message}")

    try:
        user_id = curr_user["_id"]
        user_input = curr_message.message.strip().lower()

        try:
            user = await db_conn["users"].find_one({"_id": ObjectId(str(user_id))}, {"on_boarded": 1})
            if user and not user.get("on_boarded", False):
                logger.info("User not onboarded, redirecting to onboarding flow")
                return await onboarding_menu_selection(curr_user, conversation_id, curr_message, db_conn)
        except Exception as e:
            logger.error(f"Error fetching user details: {e}")
            return Response(message=f"Error fetching user details: {e}", error_code="5")

        # ---- Menu Matching (number OR text) ----
        # if user_input in ["4", "get started with onboarding", "onboarding", "start onboarding"]:
        #     return await onboarding_menu_selection(curr_user, conversation_id, curr_message, db_conn)
        # if user_input in ["1", "upload your blood test", "blood test", "upload blood"]:
        #     return await blood_test_menu_selection(curr_user, conversation_id, curr_message, db_conn)

        # elif user_input in ["2", "tell me about your health goals", "health goals", "goals"]:
        #     return await health_goal_menu_selection(curr_user, conversation_id, curr_message, db_conn)

        # elif user_input in ["1", "ask a health question", "health question", "question"]:
        #     return await ask_question_menu_selection(curr_user, conversation_id, db_conn)

        if user_input in ["2", "no", "no questions", "no questions.", "no question", "no question.","no, i don't have any question at the moment.", "no i don't have any question at the moment"]:
            logger.info("Menu matched → forwarding to respective handler")
            
            await store_new_message(conversation_id=conversation_id, msg=no_questions_response,
                            msg_type="question", msg_category="health_conversation_companion",
                            sender_id="server", sender_role="server",
                            receiver_id=user_id, user_id=user_id,
                            db_conn=db_conn, store_as_last=True,
                        )
            return Response(
                success=1,
                data={
                    "reply": FastAPIResponse(content=get_xml_response(no_questions_response), media_type="application/xml")
                }
            )
        elif user_input in ["1", "ask a health question", "health question", "question"]:
            return await ask_question_menu_selection(curr_user, conversation_id, db_conn)

        # ---- Fallback: Start Health Companion ----
        logger.info("No menu match → starting health companion flow")
        conversation_response: Response = await handle_health_conversation(
            curr_msg=curr_message,
            conversation_id=conversation_id,
            curr_user=curr_user,
            db_conn=db_conn
        )
        if conversation_response.success:
            return conversation_response
        
        await store_new_message(conversation_id=conversation_id, msg=service_unavailable,
                            msg_type="question", msg_category="health_conversation_companion",
                            sender_id="server", sender_role="server",
                            receiver_id=user_id, user_id=user_id,
                            db_conn=db_conn, store_as_last=True,
                        )
        return Response(
            success=1,
            data={
                "reply": FastAPIResponse(content=get_xml_response(service_unavailable), media_type="application/xml")
            }
        )


    except Exception as e:
        logger.error(f"Error while handling the menu response {e}")
        return Response(message=f"Error while handling the menu response {e}", error_code="6")


if __name__ == "__main__":
    msg = TwilioMessage(message="4", mobile_number="+923104050226")
    asyncio.run(handle_menu_reply({"_id": "690881e7f7cb9ce112c38a1e"}, "690882faf7cb9ce112c38a21", msg, None))