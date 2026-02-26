from pathlib import Path
import sys
import asyncio
from typing import Optional, Any
from fastapi.responses import JSONResponse
from time import time
import openai
from config import OpenAi
import boto3
import uuid
import os
import json
import subprocess
from pymongo import DESCENDING
try:
    from models.response import Response
    from config import Twilio
    from features.twilio_feature import twilio_client
    from models.twilio import TwilioMessage
    from utils.store_new_message import store_new_message
    from logging_config import logger
    from db import get_db_conn

except ImportError:
    # for single file run
    # root path of the project
    project_root = Path().resolve()
    sys.path.append(str(project_root))

    from models.response import Response
    from features.twilio_feature import twilio_client
    from config import Twilio
    from models.twilio import TwilioMessage
    from utils.store_new_message import store_new_message
    from logging_config import logger
    from db import get_db_conn


file_error_code = "SND_MSG"


async def delete_s3_object(s3, bucket, key):
    try:
        await asyncio.sleep(5) 
        s3.delete_object(Bucket=bucket, Key=key)
        logger.info(f"S3 object deleted: {key}")
    except Exception as e:
        logger.error(f"Failed to delete S3 object {key}: {e}")

async def send_voice_note(mobile_number, body, **kwargs):
    logger.info(f"Sending voice note to {mobile_number}")
    client = openai.OpenAI(api_key=OpenAi.api_key)
    #Convert text to speech using some TTS service
    


    """
    Converts text to voice note (OGG),
    uploads to S3,
    returns Twilio-ready presigned URL
    """

    # # ---------- Paths (Heroku-safe) ----------
    # opus_path = "/tmp/voice.opus"
    # ogg_path = "/tmp/voice.ogg"

    # ---------- Step 1: Generate Opus from OpenAI ----------
    audio_response = client.audio.speech.create(
        model="gpt-4o-mini-tts",
        voice="marin",
        input=body,
        instructions="Speak in a positive tone and British English accent.",
        response_format="opus"
    )

    opus_file = "voice.opus"
    with open(opus_file, "wb") as f:
        f.write(audio_response.read())

    # ---------- 2️⃣ Convert OPUS → OGG (OPUS inside OGG) ----------
    ogg_file = "voice.ogg"

    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i", opus_file,
            "-c:a", "copy",   # keep OPUS codec
            "-ac", "1",       # mono (WhatsApp requirement)
            ogg_file
        ],
        check=True
    )

# ---------- 3️⃣ Upload to S3 ----------
    s3 = boto3.client(
        "s3",
        aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
        aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
        region_name=os.getenv("AWS_REGION")
    )

    file_key = f"voice_notes/{uuid.uuid4()}.ogg"

    with open(ogg_file, "rb") as f:
        s3.put_object(
            Bucket=os.getenv("AWS_S3_BUCKET_NAME"),
            Key=file_key,
            Body=f,
            ContentType="audio/ogg"
        )

    # ---------- Step 4: Generate presigned URL ----------
    audio_url = s3.generate_presigned_url(
        "get_object",
        Params={
            "Bucket": os.getenv("AWS_S3_BUCKET_NAME"),
            "Key": file_key
        },
        ExpiresIn=3600  # 1 hour
    )


    print(f"Audio file uploaded to S3: {audio_url} ok")
   
    # Implement the logic to send a voice note via Twilio WhatsApp API
    try:
        message_response = twilio_client.messages.create(
            body=body,
            from_=f"whatsapp:{Twilio.TWILIO_WHATSAPP_NUMBER}",
            to=f"whatsapp:{mobile_number}",
            media_url=[audio_url]  # Replace with actual media URL
        )
        logger.info(f"Voice note sent successfully, SID: {message_response.sid}")  

        
        
        if kwargs:
            try:
                conversation_id: Optional[str] = kwargs.get("conversation_id")
                msg_type: Optional[str] = kwargs.get("msg_type")
                user_id: Optional[str] = kwargs.get("user_id")
                receiver_id: Optional[str] = kwargs.get("receiver_id")
                msg_category: Optional[str] = kwargs.get("msg_category")
                sender_id: Optional[str] = kwargs.get("sender_id")
                sender_role: Optional[str] = kwargs.get("sender_role")
                db_conn: Any = kwargs.get("db_conn")
                store_as_last: bool = kwargs.get("store_as_last", False)

                await store_new_message(
                    conversation_id=conversation_id,
                    msg=body,  
                    msg_type=msg_type,
                    msg_category=msg_category,
                    sender_id=sender_id,
                    sender_role=sender_role,
                    receiver_id=receiver_id,
                    user_id=user_id,
                    store_as_last=store_as_last,
                    db_conn=db_conn,
                    # media_type="voice_note"
                )
            except Exception as e:
                logger.error(f"Error while storing voice note message in DB: {e}")  

    except Exception as e:
        logger.error(f"Error sending voice note: {e}")
        return Response(success=0, message=f"Error sending voice note: {e}", error_code="SND_VN_MSG")
    # ✅ Delete audio after successful send
    asyncio.create_task(delete_s3_object(
        s3=s3,
        bucket=os.getenv("AWS_S3_BUCKET_NAME"),
        key=file_key
    ))
    return Response(success=1, message="Voice note sent successfully")


def message_post_preprocessing(message: str) -> str:
    """
    Post-process message:
    - Replace '**' with '*'
    - Remove all '#' characters (anywhere)
    - Replace em dash (—) with a comma, keeping original spacing
    """
    print("in post processing")
    if not isinstance(message, str):
        print("Input must be a string")
        raise ValueError("Input must be a string")

    # 1. Replace double asterisks with single
    message = message.replace("**", "*")

    # 2. Remove all hash symbols
    message = message.replace("### ", "")
    message = message.replace("## ", "")
    message = message.replace("# ", "")
    
    # 3. Replace em dashes with commas (keep spacing as is)
    message = message.replace(" — ", ", ")
    message = message.replace("—", ", ")
    message = message.replace("```", "")
    print("returning from processing")
    return message

async def send_whatsapp_msg_worker(mobile_number: str, body: str, **kwargs) -> Response:
    """
    Sends a WhatsApp message, extracting various parameters from kwargs.

    Args:
        mobile_number: receiver number
        body: message body
        **kwargs: Arbitrary keyword arguments, expected to include:
                  - conversation_id (str, optional)
                  - msg_type (str, optional)
                  - user_id (str, optional)
                  - receiver_id (str, optional)
                  - msg_category (str, optional)
                  - sender_id (str, optional)
                  - sender_role (str, optional)
                  - db_conn (Any, optional)
                  - store_as_last (bool, optional, defaults to False)
                  - pdf_path (str, optional)
    """

    logger.info(f"Entered in send whatsapp function{int(time()*1000)}")
    body = message_post_preprocessing(body)
    logger.info(f"body:{body}")

     # Extract template params if present
    content_sid = kwargs.get("content_sid")
    content_variables = kwargs.get("content_variables")

    # ---------------- TEMPLATE MESSAGE PATH ----------------
    if content_sid:
        try:
            logger.info(f"Sending WhatsApp template message:{content_sid} with variables: {content_variables}")
            message_response = twilio_client.messages.create(
                from_=f"whatsapp:{Twilio.TWILIO_WHATSAPP_NUMBER}",
                to=f"whatsapp:{mobile_number}",
                content_sid=content_sid,
                content_variables=json.dumps(content_variables or {})
            )
            logger.info(f"Template message sent: {message_response}")

            # Store template message in DB
            db_conn = kwargs.get("db_conn")
            if db_conn:
                await store_new_message(
                    conversation_id=kwargs.get("conversation_id"),
                    msg=f"TEMPLATE:{content_sid}",
                    msg_type=kwargs.get("msg_type"),
                    msg_category=kwargs.get("msg_category"),
                    sender_id=kwargs.get("sender_id"),
                    sender_role=kwargs.get("sender_role"),
                    receiver_id=kwargs.get("receiver_id"),
                    user_id=kwargs.get("user_id"),
                    store_as_last=kwargs.get("store_as_last", False),
                    db_conn=db_conn,
                )

            return Response(
                success=1,
                message="Template message sent successfully",
                data={"sid": message_response.sid}
            )

        except Exception as e:
            logger.error(f"Error sending template message: {e}")
            return Response(success=0, message=f"Error sending template: {e}")
    if kwargs:
        try:           
            logger.info(f"kwargs in send whatsapp function:{kwargs}")
        
            #See if msg is voice note respond in voice note format
            db_conn = kwargs.get("db_conn")
            logger.info(f"msg type in send msg function:{kwargs.get("msg_type")}, media_type:{kwargs.get("media_type")}")
            # voice_note_message = db_conn['users'].find_one({"mobile_number":mobile_number,"last_message.media_type":"voice_note"},{"last_message.media_type":1})
            # Find the latest message for this mobile_number
            latest_msg_doc = await db_conn['messages'].find_one(
                {"conversation_id": kwargs.get("conversation_id")},
                sort=[("timestamp", DESCENDING)],  # sort by timestamp descending
                projection={"media_type": 1}  # only include field
            )
            print("latest_msg_doc", latest_msg_doc)
            # Check if latest message exists and its media_type is "voice_note"
            if latest_msg_doc and latest_msg_doc.get("media_type") == "voice_note":
                logger.info(f"Message is voice note, sending as voice note, msg: voice_note_message:{latest_msg_doc} body: {body}")
                return await send_voice_note(mobile_number, body, **kwargs)
        except Exception as e:
            logger.error(f"Error checking for voice note message: {e}")
    try:
        # Split message into 1600-character safe chunks
        MAX_CHARS = 1600
        OVERHEAD = 10  # reserve space for "(x/y) "
        CHUNK_SIZE = MAX_CHARS - OVERHEAD

        if len(body) > MAX_CHARS:
            logger.info(f"Message is greater than {MAX_CHARS} characters: {len(body)}")

            parts = []
            start = 0
            while start < len(body):
                # Determine chunk end position
                end = start + CHUNK_SIZE
                if end < len(body):
                    # Try to find the last space before the limit
                    space_pos = body.rfind(" ", start, end)
                    if space_pos != -1 and space_pos > start:
                        end = space_pos
                # Slice the part safely
                part = body[start:end].strip()
                parts.append(part)
                start = end
        else:
            parts = [body.strip()]

        message_sids = []

        for idx, part in enumerate(parts):
            # Add numbering prefix only if message was long
            if len(body) > MAX_CHARS:
                part_with_count = f"({idx + 1}/{len(parts)}) {part}"
            else:
                part_with_count = part

            # Just to be extra safe
            if len(part_with_count) > MAX_CHARS:
                part_with_count = part_with_count[:MAX_CHARS]

            

            temp_kwargs = {
                "body": part_with_count,
                "from_": f"whatsapp:{Twilio.TWILIO_WHATSAPP_NUMBER}",
                "to": f"whatsapp:{mobile_number}"
            }

            pdf_path: Optional[str] = kwargs.get("pdf_path")
            if pdf_path and idx == 0:
                temp_kwargs["media_url"] = [pdf_path]

            logger.info(f"Sending part {idx + 1}/{len(parts)}, len={len(part_with_count)}")
            message_response = twilio_client.messages.create(**temp_kwargs)
            logger.info(f"Message part sent, response {message_response}")
            
            message_sids.append(message_response.sid)

            logger.info(f"Part {idx + 1}/{len(parts)} sent successfully, length={len(part)}")

            # Optional: small delay between sends to avoid rate limit
            # await asyncio.sleep(0.1)

        logger.info("All message parts sent successfully")

        # --- Store the full message into DB ---
        if kwargs:
            try:
                conversation_id: Optional[str] = kwargs.get("conversation_id")
                msg_type: Optional[str] = kwargs.get("msg_type")
                user_id: Optional[str] = kwargs.get("user_id")
                receiver_id: Optional[str] = kwargs.get("receiver_id")
                msg_category: Optional[str] = kwargs.get("msg_category")
                sender_id: Optional[str] = kwargs.get("sender_id")
                sender_role: Optional[str] = kwargs.get("sender_role")
                db_conn: Any = kwargs.get("db_conn")
                store_as_last: bool = kwargs.get("store_as_last", False)

                await store_new_message(
                    conversation_id=conversation_id,
                    msg=body,  # store full message, not individual parts
                    msg_type=msg_type,
                    msg_category=msg_category,
                    sender_id=sender_id,
                    sender_role=sender_role,
                    receiver_id=receiver_id,
                    user_id=user_id,
                    store_as_last=store_as_last,
                    db_conn=db_conn
                )

            except Exception as e:
                logger.error(f"Error while storing message in DB: {e}")
        logger.info(f"returning from send whatsapp function")
        return Response(success=1, message="Message sent successfully", data={"sids": message_sids})

    except Exception as e:
        logger.error(f"Error sending message: {e}")
        return Response(success=0, message=f"Error sending msg: {e}")


async def send_whatsapp_msg_function(msg: TwilioMessage) -> Response:
    
    try:
        resp: Response = await send_whatsapp_msg_worker(msg.mobile_number, msg.message)
        status_code = 200 if resp.success else 400
        return JSONResponse(status_code=status_code, content=resp.model_dump())
    
    except Exception as e:
        logger.error = f"Error sending message: {e}"
        return JSONResponse(status_code=500, content={"message": f"Error sending message: {e}", "success": 0})


if __name__ == "__main__":
    message = """emphases"""
    
    msg = TwilioMessage(message=message, mobile_number="+923104050226")
    asyncio.run(send_whatsapp_msg_function(msg))