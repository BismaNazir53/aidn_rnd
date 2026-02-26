from pathlib import Path
import sys
import asyncio
import traceback
from fastapi.responses import Response as FastAPIResponse, JSONResponse
from time import time

import openai
from config import OpenAi, Twilio
import requests
from db import get_db_conn
from features.twilio_feature import twilio_client
from fastapi import Form
from requests.auth import HTTPBasicAuth
from features.openai_feature.medical_assistant import MedicalAssistant
try:
    from models.response import Response
    from models.twilio import  TwilioMessage
    from .check_consent import check_consent
    from logging_config import logger
    from utils.whatsapp_msgs import *
    from db import get_db_conn
    from .workflow_router import workflow_router
    from models.user import User

except ImportError:
    # for single file run
    # root path of the project
    project_root = Path().resolve()
    sys.path.append(str(project_root))

    from models.response import Response
    from models.twilio import TwilioMessage
    from utils.whatsapp_msgs import *
    from logging_config import logger
    from db import get_db_conn
    from .check_consent import check_consent
    from models.user import User
    from .workflow_router import workflow_router

file_error_code = "00"


def is_message_valid(message: str) -> Response:
    """
    Check the validity of the message,
    Empty, ....
    """
    response = Response()
    logger.info(f"Checking the validity of the message")

    try:

        # True if empty
        is_empty =  not len(message) > 0
        if is_empty:
            logger.warning(f"Message is empty")
            response.error_code = "1"
            return response
        
        response.success = 1
        logger.info("Successfully checked the validity of the message")
        return response
        
    except Exception as e:
        response.error_code = "2"
        logger.error(f"Error while checking validity of the message--{e}--{response.error_code}")
        return response


async def delete_user(mobile_number: str):
    logger.info(f"deleting user {mobile_number}")
    db_conn = await get_db_conn()
    deleted_doc = await db_conn["users"].find_one_and_delete(
        {"mobile_number": mobile_number},
        projection={"_id": 1}
    )

    if deleted_doc:
        user_id = deleted_doc["_id"]
    else:
        user_id = None
    # db_conn["users"].delete_one({"mobile_number": mobile_number})
    if user_id:
        logger.info(f"Deleting related data for user id: {user_id}")
        db_conn["conversations"].delete_one({"user_id": str(user_id)})
        db_conn["summaries"].delete_one({"user_id": str(user_id)})
        db_conn["threads"].delete_many({"user_id": str(user_id)})
        db_conn["onboarding"].delete_one({"user_id": str(user_id)})
        


async def show_summary(mobile_number: str):
    logger.info(f"showing summary {mobile_number}")
    db_conn = await get_db_conn()
    user = await db_conn["users"].find_one({"mobile_number": mobile_number})
    user_id = user['_id']
    
    summary = await db_conn['onboarding'].find_one({"user_id":str(user_id)},{"_id":0,'summary':1})
    # print(f"summary: {user_id} {summary}")
    return summary


async def reset_onboarding(mobile_number: str):
    logger.info(f"resetting user onboarding {mobile_number}")
    db_conn = await get_db_conn()
    user = await db_conn["users"].find_one(
        {"mobile_number": mobile_number},
        {"on_boarded": 1}
    )
    logger.info(f"user to reset onboarding:{user}")
    if user:
        user_id = user["_id"] 
        logger.info(f"Deleting onboarding for user:{user_id}")
        if user.get("on_boarded") is True:
            # If onboarded → update + reduce score
            result = await db_conn["users"].find_one_and_update(
                {"mobile_number": mobile_number},
                {
                    "$set": {"on_boarded": False},
                    "$inc": {"profile_score": -40}
                }
            )
            await db_conn["onboarding"].delete_one({"user_id":str(user_id)})

        else:
            logger.info(f"user is not onboarded, deleting onboarding history:{user_id}")
            # If not onboarded → delete from onboarding collection
            await db_conn["onboarding"].delete_one({"user_id":str(user_id)})
            await db_conn["threads"].delete_one({"user_id":str(user_id), "thread_type":"onboarding"})

async def cheat_codes():
    reply = '''We’re currently in a testing phase 🧪 with doctors and developers trying out different cases to improve the system.  
Here are the special test commands you can use:  
🗑️ Type *delete me* your profile will be deleted so you can restart testing from scratch  
🐞 Type *report bug* our team will log the last message as a bug report with timestamp for review  
⚡Type *show summary* Your onboarding summary will be shown
These help us test and improve your experience 😊'''
    #♻ Type *reset onboarding* Your onboarding details will be discarded and your onboard status will be set to False so you can restart onboarding.

    return reply

async def receive_whatsapp_message_function_worker(msg: TwilioMessage) -> Response:
    
    if msg.media_type == "unsupported_media":
            return Response(data={"reply": FastAPIResponse(content=get_xml_response("Please send a valid message."), media_type="application/xml")})
        
    logger.info(f"Working on a new message: {msg}")
    db_conn = await get_db_conn()
    
    logger.info(f"Got connection: {msg.mobile_number} ")
    try:
        # Fetch user by mobile number, if user not exist, create new
        curr_user: dict | None = None
        logger.info(f"Got current user: {msg.mobile_number}")
        try:
            logger.info(f"Getting user details for mobile: {msg.mobile_number}")

            curr_user: dict = await db_conn["users"].find_one({"mobile_number": msg.mobile_number})
            if curr_user is None:
                logger.info(f"User does not exists. Adding new user with contact")

                new_user = User(mobile_number=msg.mobile_number)

                new_user_resp = await db_conn["users"].insert_one(new_user.model_dump())

                # case: error in checking or adding user
                if not new_user_resp.acknowledged or not new_user_resp.inserted_id:
                    # send service unavailalbe msg
                    return Response(data={"reply": FastAPIResponse(content=get_xml_response(service_unavailable), media_type="application/xml")})
                
                return Response(success=1, data={"reply": FastAPIResponse(content=intitial_message, media_type="application/xml")})
                
            # convert objectid to str
            curr_user["_id"] = str(curr_user["_id"])

        except Exception as e:
            logger.error(f"Error checking and adding the user: {e} {int(time() * 1000)}")
            return Response(message=f"Error checking and adding the user: {e}", error_code="7")
        
        # get last message from user document
        last_message = curr_user.get("last_message")

        # move the flow to consent checking, means user is user, and has not yet accepted the consent
        if last_message is None:
            # case: if user already exists, check if consent is True 
            # and generate reply accordingly        
            try:
                consent_response: Response = await check_consent(msg, curr_user, db_conn)
                # consent is false or none
                # if consent_response.success and consent_response.data.get("reply"):
                if consent_response.success:
                    return consent_response
                
                # exception: error at handling consent logic
                elif not consent_response.success:
                    return consent_response

            except Exception as e:
                consent_exception = Response(message=f"Error checking the consent of the user: {e}", error_code="11")
                logger.error(f"{consent_exception.message}")
                return consent_exception
            
        if msg.media_type == "voice_note":
            logger.info(f"Message is voice note, routing to vn handler, msg:{msg}")
            
            vn_result = await receive_whatsapp_vn(MediaUrl0=msg.media_url, MediaContentType0=msg.media_type, message=msg)    
            if 'success' in vn_result and vn_result['success'] == 1:
                msg.message = vn_result['transcription'].text
            else:
                return Response(message="Error processing voice note", error_code="12")
        # send the message to message router, which will decide which workflow to trigger to send the
        logger.info(f"Calling workflow router for user:{curr_user}")
        return await workflow_router(msg=msg, curr_user=curr_user, db_conn=db_conn)
    
    except Exception as e:
        tb_str = traceback.format_exc()
        exception_response = Response(message=f"Error while processing the received msg: {e}\n{tb_str}", error_code="13")
        logger.error(f"{exception_response.message}")
        return exception_response

async def receive_whatsapp_vn(MediaUrl0: str = Form(...), MediaContentType0: str = Form(...), message: TwilioMessage = None):
    client = openai.OpenAI(api_key=OpenAi.api_key)

    logger.info(f"Receiving voice note:{message}")
    """
    Twilio sends voice notes via POST. MediaUrl0 is the URL of the VN.
    """

    # Step 1: Download the audio from Twilio
    print(f"form:{Form}")
    response = requests.get(
        MediaUrl0,
        auth=HTTPBasicAuth(Twilio.TWILIO_ACCOUNT_SID, Twilio.TWILIO_AUTH_TOKEN)
    )
    # response = requests.get(MediaUrl0)
    print("response", response)
    if response.status_code != 200:
        print(
            f"Failed to download audio from Twilio. Status code: {response.status_code}"
        )
        return {"success": 0, "message": "Failed to download audio from Twilio"}
    print(f"response:{response}")
    audio_bytes = response.content

    # Step 2: Save to a temp file
    temp_audio_path = "/tmp/input_audio"
    ext = MediaContentType0.split(";")[0].split("/")[-1]  # always "ogg"
    temp_audio_path += f".{ext}"

    with open(temp_audio_path, "wb") as f:
        f.write(audio_bytes)
    print("calling whisper")
    # Step 3: Send to OpenAI Whisper
    with open(temp_audio_path, "rb") as audio_file:
        transcription = client.audio.transcriptions.create(
            file=("voice_note.ogg", audio_file, "audio/ogg"),  
            model="whisper-1",
            response_format="verbose_json",
            timestamp_granularities=["segment"]
        )
        print("transcription", transcription.text)
    db_conn = await get_db_conn()
    db_conn['vn_testing'].insert_one({
        "from": "+923104050226",
        "text": transcription.to_dict(),
        "media_url": MediaUrl0,
        "media_type": MediaContentType0
    })
    return {"success": 1, "transcription": transcription}


async def short_codes(msg: TwilioMessage) -> Response:
    logger.info(f"Checking for short codes in message: {msg.message}")
    response = Response()
    try:
        if msg.message.lower() == "delete me" or msg.message.lower() == "delete me.":
            await delete_user(msg.mobile_number)
            response.success = 1
            response.data = {"reply": FastAPIResponse(content=get_xml_response(profile_deleted), media_type="application/xml")}
            return response

        # if msg.message.lower() == "reset onboarding" or msg.message.lower() == "reset onboarding.":
        #     await reset_onboarding(msg.mobile_number)
        #     response.success = 1
        #     response.data = {"reply": FastAPIResponse(content=get_xml_response(onboarding_reset), media_type="application/xml")}
        #     return response

        if msg.message.lower() == "show summary" or msg.message.lower() == "show summary.":
            summary = await show_summary(msg.mobile_number)
            if summary and 'summary' in summary:                
                res = summary['summary']
            else:
                res = "Your onboarding summary has not been created yet. Please complete your onboarding to get the summary."
            response.success = 1
            response.data = {"reply": FastAPIResponse(content=get_xml_response(res), media_type="application/xml")}
            return response

        if msg.message.lower() == "cheat code" or msg.message.lower() == "cheat codes" or msg.message.lower() == "cheat code." or msg.message.lower() == "cheat codes.":
            result = await cheat_codes()
            response.success = 1
            response.data = {"reply": FastAPIResponse(content=get_xml_response(result), media_type="application/xml")}
            return response

        return response  # no short code matched, success=0

    except Exception as e:
        response.message = f"Error processing short codes: {e}"
        response.error_code = "14"
        logger.error(f"{response.message}--{response.error_code}")
        return response
    

async def receive_whatsapp_message_function(msg: TwilioMessage):
    logger.info(f"Received new message: {msg}")

    short_code_response: Response = await short_codes(msg)
    if short_code_response.success:
        return short_code_response.data.get("reply", "")

    try:
    
        logger.info(f"No short code matched, proceeding to normal message processing")
        new_message_response: Response = await asyncio.wait_for(receive_whatsapp_message_function_worker(msg), timeout=30)
        
        if new_message_response.success:
            return new_message_response.data.get("reply", "")
        else:
            new_message_response.error_code = file_error_code + new_message_response.error_code
            logger.info(f"Issue generating reply: {new_message_response.message}--{new_message_response.error_code}")
            return JSONResponse(status_code=404, content=new_message_response.model_dump())
        
    except asyncio.TimeoutError:
        logger.error(f"Request taking more than 30 seconds")
        return FastAPIResponse(content=get_xml_response(service_unavailable), media_type="application/xml")
    
    except Exception as e:
        exception_response = Response(message=f"Error receiving and replying to message: {e}")
        exception_response.error_code = file_error_code + "5"
        tb_st = traceback.format_exc()
        logger.error(f"{exception_response.message}--{exception_response.error_code}\n{tb_st}")
        return JSONResponse(status_code=500, content=exception_response.model_dump())


if __name__ == "__main__":
    msg = TwilioMessage(message="cheat code", mobile_number="+923104050226")
    response = asyncio.run(receive_whatsapp_message_function(msg))
    print(response)
    # print(show_summary("+923021784489"))
