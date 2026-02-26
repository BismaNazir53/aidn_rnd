from pathlib import Path
import sys
import asyncio
from time import time
from bson import ObjectId
try:
    from models.response import Response
    from .handle_blood_report.handle_blood_report import handle_upload_blood_test
    from logging_config import logger
    from utils.whatsapp_msgs import *
    from models.twilio import TwilioMessage
    from .menu_handler import handle_menu_reply
    from .handle_onboarding.handle_onboarding import handle_onboarding
    from utils.get_menu import send_menu
    from .handle_ask_question.handle_ask_questions import handle_ask_question
    from .handle_health_goal.handle_health_goal import handle_health_goal
    from utils.store_new_message import store_new_message
    from .handle_conversation_companion.handle_health_conversation import handle_health_conversation
    from config import Buffer  # <-- NEW
    from utils.get_conversation_id import get_conversation_id
    from .handle_doctor_outbound import handle_doctor_outbound
    from .handle_onboarding.menu_selection import onboarding_menu_selection
except ImportError:
    # for single file run
    # root path of the project
    project_root = Path().resolve()
    sys.path.append(str(project_root))

    from models.response import Response
    from .handle_blood_report.handle_blood_report import handle_upload_blood_test
    from logging_config import logger
    from utils.whatsapp_msgs import *
    from models.twilio import TwilioMessage
    from .menu_handler import handle_menu_reply
    from .handle_onboarding.handle_onboarding import handle_onboarding
    from utils.get_menu import send_menu
    from .handle_ask_question.handle_ask_questions import handle_ask_question
    from .handle_health_goal.handle_health_goal import handle_health_goal
    from utils.store_new_message import store_new_message
    from .handle_conversation_companion.handle_health_conversation import handle_health_conversation
    from config import Buffer  # <-- NEW
    from utils.get_conversation_id import get_conversation_id
    from handle_doctor_outbound import handle_doctor_outbound
    from .handle_onboarding.menu_selection import onboarding_menu_selection
# async def get_conversation_id(user_id: str, db_conn) -> Response:
#     """
#     Given the mobile number, return the conversation id of the chat
#     """

#     response = Response()
#     logger.info(f"Getting the conversation id")

#     try:
#         conversation_response = await db_conn["conversations"].find_one({"user_id": user_id}, {"_id": 1})

#         if conversation_response:
#             logger.info(f"Successfully get the user's conversation")
#             response.data = {"conversation_id": str(conversation_response["_id"])}

#             response.success = 1
#             return response
        
#         logger.info("No conversation found for the user")
#         return response
    
#     except Exception as e:
#         logger.error(f"Error getting the user's conversation id: {e}")
#         return response

    
async def check_user_onboarded(curr_user: dict, db_conn) -> Response:
    """
    Check if user is onboarded
    """
    logger.info(f"Checking if user is onboarded")

    try:
        user_id = curr_user["_id"]
        user = await db_conn["users"].find_one({"_id": ObjectId(str(user_id))}, {"on_boarded": 1})
        if user and user.get("on_boarded", False):
            logger.info("User is onboarded")
            return Response(success=1, message="User is onboarded")
        else:
            logger.info("User is not onboarded")
            return Response(success=0, message="User is not onboarded")
    except Exception as e:
        exception_response = Response(message=f"Error checking if user is onboarded: {e}")
        logger.error(f"Error checking if user is onboarded: {e}")
        return exception_response
    

async def workflow_router(msg: TwilioMessage, curr_user: dict, db_conn) -> Response:

    logger.info(f"Generating reply according to user's message: {msg.message}")
    
    user_id = curr_user["_id"]
    last_message = curr_user["last_message"]
    message = last_message["message"]
    message_category = last_message["message_category"]

    # CURRENT BUFFER TIME: 300 minutes (6 hours)
    # NEW: take from config buffer, fallback to existing 12 hrs if missing
    buffer_min_ms = getattr(Buffer, "VALUE_MS", 604800000) 

    logger.info(f"Getting conv id:{int(time() * 1000)}")
    # get the conversation id for the user
    conversation_id_response: Response = await get_conversation_id(user_id, db_conn)
    logger.info(f"Returned from Getting conv id:{int(time() * 1000)}")
    
    if not conversation_id_response.success:
        logger.info(f"No previous conversation found for the user id")
        return conversation_id_response
    
    conversation_id = conversation_id_response.data["conversation_id"]

    logger.info(f"Getting the receiver id.")

    receiver_id = "server"

    if message_category == "doctor_outbound":
        logger.info("last message was related to doctor outbound.")
        logger.info(f"Going in doctor outbound function:{int(time() * 1000)}")
        doctor_outbound_response: Response = await handle_doctor_outbound(msg.message, user_id, conversation_id, db_conn)
        logger.info(f"Going out of doctor outbound function:{int(time() * 1000)}")
        
        if doctor_outbound_response.success:
            return doctor_outbound_response
    
        
    logger.info(f"Receiver id: [{receiver_id}]")
    
    logger.info(f"Going in storing msg:{int(time() * 1000)}")
    # store user's curr message to DB
    await store_new_message(sender_role="patient", receiver_id=receiver_id, 
                                msg_category=message_category, msg_type="question",
                                msg=msg.message, user_id=user_id,
                                sender_id=user_id, conversation_id=conversation_id,
                                db_conn=db_conn,
                                media_type=msg.media_type
                            )
    logger.info(f"Successfully stored the user new message in db.")

    
    # case: if user type M, return main menu
    if msg.message.lower() ==  "ask aidn" or msg.message.lower() == "ask aidan"  or msg.message.lower() == "ask aidan.":
        logger.info(f"Going in send_menu")
        menu_response: Response = await send_menu(curr_user=curr_user, conversation_id=conversation_id, 
                                                  mobile_number=msg.mobile_number, db_conn=db_conn, 
                                                  refresh_tokens=True)
        logger.info(f"Going in send_menu:{int(time() * 1000)}")
        if menu_response.success:
            return menu_response
    

    # Buffer check — if outside window, show menu (companion won't run)
    now_ms = int(time() * 1000)
    logger.info(f"Current time ms: {now_ms}, last message time ms: {last_message.get('timestamp')}, buffer ms: {buffer_min_ms}")    
    if last_message.get("timestamp") and now_ms - last_message.get("timestamp") >= buffer_min_ms:
        logger.info(f"User's last message exceeded buffer; sending menu")
        return await send_menu(
            curr_user=curr_user,
            conversation_id=conversation_id,
            mobile_number=msg.mobile_number,
            db_conn=db_conn
        )

    logger.info(f"last message is of category {message_category}")   

    # if last message was menu, check which option the user has select [1,2,3,4] else display menu again
    if message_category == "menu":
        handle_menu_reply_response: Response =  await handle_menu_reply(curr_user=curr_user, conversation_id=conversation_id, curr_message=msg, db_conn=db_conn)
        if handle_menu_reply_response.success:
            return handle_menu_reply_response
        

    elif message_category == "health_goal":
        logger.info("last message was related to health goal")

        server_last_question = message
        onboarding_response: Response = await handle_health_goal(curr_msg=msg, conversation_id=conversation_id, 
                                                                 curr_user=curr_user, db_conn=db_conn
                                                            )
        if onboarding_response.success:
            return onboarding_response
    

    # elif message_category == "blood_test":
    #     logger.info("last message was related to uploading blood test")

    #     server_last_question = message
    #     onboarding_response: Response = await handle_upload_blood_test(curr_msg=msg, conversation_id=conversation_id, 
    #                                                                    user_id=user_id, db_conn=db_conn
    #                                                         )
    #     if onboarding_response.success:
    #         return onboarding_response


    elif message_category == "onboarding":
        logger.info("last message was related to onboarding")
        server_last_question = message
        onboarding_response: Response = await handle_onboarding(curr_msg=msg, server_last_question=server_last_question,
                                                                conversation_id=conversation_id, user_id=user_id,
                                                                db_conn=db_conn
                                                            )
        logger.info(f"Going out of handle_onboarding")
        if onboarding_response.success:
            return onboarding_response


    elif message_category == "health_question":
        ask_question_response: Response = await handle_ask_question(curr_msg=msg, conversation_id=conversation_id, 
                                                                    user_id=user_id, db_conn=db_conn
                                                                )
        if ask_question_response.success:
            return ask_question_response


    elif message_category in ["health_conversation_companion", "daily_tips", "menu"]:
        logger.info(f"last message was related to health conversation companion ({message_category})")
        conversation_response: Response = await handle_health_conversation(
            curr_msg=msg,
            conversation_id=conversation_id,
            curr_user=curr_user,
            db_conn=db_conn
        )
        if conversation_response.success:
            return conversation_response
        

    logger.info(f"Sending default menu")
    return await send_menu( 
        curr_user=curr_user, 
        conversation_id=conversation_id, 
        mobile_number=msg.mobile_number, 
        db_conn=db_conn
    )


if __name__ == "__main__":
    msg = TwilioMessage(message="hi", mobile_number="+923067494083")
    response = asyncio.run(workflow_router(msg))
    print(response)