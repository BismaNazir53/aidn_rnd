import json
import sys
from pathlib import Path
from fastapi.responses import Response as FastAPIResponse
from time import time as curr_time
from bson import ObjectId
import os
try:
    from models.response import Response
    from models.twilio import  TwilioMessage
    from logging_config import logger
    from utils.whatsapp_msgs import *
    from models.conversation import Conversation
    from utils.store_new_message import store_new_message
    from features.twilio_feature.handle_onboarding.menu_selection import onboarding_menu_selection
except ImportError:
    # for single file run
    # root path of the project
    project_root = Path().resolve()
    sys.path.append(str(project_root))

    from models.response import Response
    from models.twilio import TwilioMessage
    from utils.whatsapp_msgs import *
    from logging_config import logger
    from models.conversation import Conversation
    from utils.store_new_message import store_new_message


file_error_code = "00"


async def update_consent(mobile_number: str, state: bool, db_conn) -> Response:
    """
    Set the `consent` field to True/False for the user with the given mobile_number.
    """
    response = Response()
    logger.info(f"Updating the consent of the user to {state}")

    try:

        profile_score = 30 if state else 0

        result = await db_conn["users"].update_one(
            {"mobile_number": mobile_number},
            {"$set": {
                "consent": state, 
                "updated_at": int(curr_time() * 1000),
                "profile_score": profile_score 
                }
            }
        )

        #If the phone number is from any number in the admin list, add user role as admin
        admin_list = json.loads(os.getenv("ADMIN_LIST", "[]"))
        if mobile_number in admin_list:
            result = await db_conn["users"].update_one(
                {"mobile_number": mobile_number},
                {"$set": {"role": ["user", "admin"]}}
            )
            logger.info(f"User with mobile number {mobile_number} is added to admin list")
        # No matching user
        if result.matched_count == 0:
            logger.info(f"User not found with: {mobile_number}")

            response.message = "User not found"
            response.error_code = "03"
        
        else:
            # User existed; check whether we actually modified anything
            if result.modified_count == 0:
                response.success = 1
                response.message = "Consent already set"
            else:
                response.success = 1
                response.message = "Consent updated successfully"
            
            logger.info(f"Consent updated successfully")
        
        return response

    except Exception as e:
        response.success = 0
        response.error_code = "02"
        logger.error(f"Error updating consent: {e}")
        return response


async def init_conversation(user_id: str, db_conn, conversation_type: str = "server_user") -> Response:
    """
    Initialize a new conversation for user
    """
    # send main menu and generate conversation and message
    logger.info("adding new conversation for user")

    try:
        # db_conn = get_db_conn()

        new_conversation = Conversation(conversation_type=conversation_type, user_id=user_id)
        
        add_conversation_response =  await db_conn["conversations"].insert_one(new_conversation.model_dump())
        
        if add_conversation_response.acknowledged and add_conversation_response.inserted_id:

            new_conversation_id = str(add_conversation_response.inserted_id)

            curr_user = await db_conn["users"].find_one({"_id": ObjectId(str(user_id))})
            curr_msg = TwilioMessage(mobile_number=curr_user["mobile_number"], message=confirmation_welcome)
            await store_new_message(sender_role="server", receiver_id=user_id, 
                                    msg_category="menu", msg_type="answer",
                                    msg=confirmation_welcome, user_id=user_id,
                                    sender_id="server", store_as_last=True,
                                    conversation_id=new_conversation_id,
                                    db_conn=db_conn
                                    )
            onboarding_menu_selection_response = await onboarding_menu_selection(curr_user, new_conversation_id, curr_msg, db_conn)
            logger.info("successfully added new conversation for user")
            
            # logger.info(f"adding the menu in the messages as first message")

            

            success_response = Response(success=1, message="Successfully initialize the conversation")
            # success_response.data = {"reply": FastAPIResponse(content=get_xml_response(confirmation_welcome), media_type="application/xml")}
            return success_response
        
        logger.info("New conversation not added")
        return Response(message="New Conversation not added")
    
    except Exception as e:
        exception_response = Response(message="Error while initializing the conversation", error_code="6")
        logger.error(f"{exception_response.message}--{exception_response.error_code}")
        return exception_response


def is_message_a_confirmation(message: str) -> Response:
    """
    Check whether the incoming message expresses confirmation intent.
    Returns a Response with:
      - success=1 and data["confirmation"]=True if it is a confirmation
      - success=1 and data["confirmation"]=False otherwise
    """

    response = Response()
    logger.info(f"Checking the confirmation of the message")
    
    
    try:

        # ignore puntuations
        text = message.strip().lower()

        confirmed = text in ["i agree"]

        response.success = 1
        response.data = {"confirmation": confirmed}
        logger.info(f"Message confirmation is: {confirmed}")
        return response

    except Exception as e:
        response.success = 0
        response.message = "Error checking the intention of the message"
        response.error_code = "2"
        logger.error(f"{response.message}: {e}")
        return response
    

def is_message_a_no_confirmation(message: str) -> Response:
    """
    Check whether the incoming message expresses rejection intent.
    Returns a Response with:
      - success=1 and data["rejection"]=True if it is a rejection
      - success=1 and data["rejection"]=False otherwise
    """
    response = Response()
    logger.info(f"Checking the rejection of the message")

    try:
        text = message.strip().lower()

        rejected = text in ["reject"]

        response.success = 1
        response.data = {"rejection": rejected}
        logger.info(f"Message confirmation is: {rejected}")

        return response

    except Exception as e:
        response.success = 0
        response.message = "Error checking rejection intent"
        response.error_code = "2"
        logger.error(f"{response.message}: {e}")
        return response


async def check_consent(msg: TwilioMessage, current_user: dict, db_conn) -> Response:
    """
    Check if the patient has accepted the consent,
    If consent is not presnet in the document, it means user is new,
    If consent is False, it means, user explicitly selected the consent to False, then no more chatting
    """

    logger.info("checking the consent of the user")
    
    try:

        consent = current_user.get("consent", None)
        
        # consent is true
        if consent:
            logger.info(f"User has already accepted the consent")
            return Response(success=1, message=f"User has already accepted the consent")
        
        # case: if consent is explicitly set to False by user
        elif consent is False:
            logger.info(f"user has explicitly rejected the conset")

            # check if curr message is start over, means user want to change their consent status
            if msg.message.lower() != "start over":
                return  Response(success=1,  data = {"reply": FastAPIResponse(content=get_xml_response(warning_about_consent_not_accpeted), media_type="application/xml")})
                
            
            logger.info(f"Removing consent key from the user. Starting over the user")
            # remove the consent from the user document
            await db_conn["users"].update_one({"mobile_number": msg.mobile_number},
                                              {"$unset": {"consent": ""}}
                                            )
                
            return Response(success=1, data = {"reply": FastAPIResponse(content=intitial_message, media_type="application/xml")})         
        
        # case: if consent key is not present in the document 
        logger.info(f"consent is not present")

        # check user's message, whether it is confirmation
        try: 
            is_a_confimation: Response = is_message_a_confirmation(msg.message)
            # if curr message is a confirmation, update consent to True
            if is_a_confimation.success and is_a_confimation.data["confirmation"]:

                update_consent_response: Response = await update_consent(msg.mobile_number, True, db_conn)
                if not update_consent_response.success:
                    # send a welcome message after confirmation is done
                    return Response(success=1, data = {"reply": FastAPIResponse(content=get_xml_response("We are sorry for the inconvience, our service is currently down"), media_type="application/xml")})
                
                # init the conversation, if user accept the consent
                init_conversation_response =  await init_conversation(current_user["_id"], db_conn=db_conn)
                
                if not init_conversation_response.success:
                    # send a welcome message after confirmation is done
                    return Response(success=1, data = {"reply": FastAPIResponse(content=get_xml_response("We are sorry for the inconvience, our service is currently down"), media_type="application/xml")})
                
                return init_conversation_response
        
        except Exception as e:
            confirmation_exception = Response(message="Error checking the confirmation of the user", error_code="8")
            logger.error(f"{confirmation_exception.message}")
            return confirmation_exception
        
        # check user's message, whether is rejection    
        try: 
            # check if the message shows the intention of rejecting the consent
            is_a_no_confirmation: Response = is_message_a_no_confirmation(msg.message)
            # if curr message is a rejection of T&C
            if is_a_no_confirmation.success and is_a_no_confirmation.data["rejection"]:
                update_consent_response: Response = await update_consent(msg.mobile_number, False, db_conn)
                
                if update_consent_response.success:
                    # send a warning message message after rejection is done
                    return Response(success=1, data = {"reply": FastAPIResponse(content=get_xml_response(warning_about_consent_not_accpeted), media_type="application/xml")})
                    
        
        except Exception as e:
            rejection_exception = Response(message="Error checking the rejection of the curr message", error_code="9")
            logger.warning(f"{rejection_exception.message}")
            return rejection_exception
        
        return Response(success=1, data={"reply": FastAPIResponse(content=intitial_message, media_type="application/xml")})
        
    except Exception as e:
        exception_response = Response(message=f"Error checking consent and onborading scenrios: {e}", error_code="10")
        logger.error(f"{exception_response.message}")
        return exception_response
    

if __name__ == "__main__":
    pass

