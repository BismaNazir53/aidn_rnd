"""
Downlaod binary files from Twilio sever and send it to GPT assistant
"""

import asyncio
import sys
from pathlib import Path
from time import time
import traceback
import httpx

try:
    from models.response import Response
    from logging_config import logger
    from utils.whatsapp_msgs import *
    from models.twilio import TwilioMessage
    from config import Twilio
    from features.openai_feature.blood_assistant.upload_reports import upload_file
    from db import get_db_conn
    from features.twilio_feature.send_whatsapp_msg import send_whatsapp_msg_worker
    from utils.refresh_token import refresh_token

except ImportError:
    # for single file run
    # root path of the project
    project_root = Path().resolve()
    sys.path.append(str(project_root))

    from models.response import Response
    from logging_config import logger
    from utils.whatsapp_msgs import *
    from models.twilio import TwilioMessage
    from config import Twilio
    from features.openai_feature.blood_assistant.upload_reports import upload_file
    from db import get_db_conn
    from features.twilio_feature.send_whatsapp_msg import send_whatsapp_msg_worker
    from utils.refresh_token import refresh_token


async def get_binary_files(media_files: list[dict]) -> Response:
    """
    Downaload a file from twilio, and return binary data for processing
    media_files: {"url": "", "type": ""}
    """

    try:
        logger.info("downloading file and converting it into binary bytes")
        auth = httpx.BasicAuth(Twilio.TWILIO_ACCOUNT_SID, Twilio.TWILIO_AUTH_TOKEN)
        timeout = httpx.Timeout(10.0, read=60.0)
        files_data = []

        for media_file in media_files:
            file_url = media_file["url"]
            media_type= media_file["type"]

            # Choose a filename (you could parse the URL, or generate your own)
            filename = f"whatsapp_upload_{int(time()*1000)}"
            if "pdf" in media_type:
                filename += ".pdf"
            else:
                # assume image; pick an extension from the mimetype
                ext = media_type.split("/", 1)[1]
                filename += f".{ext}"

            async with httpx.AsyncClient(auth=auth, timeout=timeout, follow_redirects=True) as client:
                async with client.stream("GET", file_url) as resp:
                    resp.raise_for_status()
                    data = bytearray()
                    async for chunk in resp.aiter_bytes(1024 * 64):
                        data.extend(chunk)
            
            files_data.append({"data": bytes(data), "filename": filename})
        
        return Response(success=1, data={"files_data": files_data})
    
    except Exception as e:
        logger.error(f"Error while loading attached file into memory: {e}")
        return Response(message=f"Error while loading attached file into memory: {e}")


async def upload_files_assistant(curr_msg: TwilioMessage, conversation_id: str, user_id: str):
    logger.info(f"waiting for 60 seconds for user to upload all reports")
    await asyncio.sleep(60)  # wait for 1 minute for user to upload all reports

    db_conn = await get_db_conn()
    # ✅ NEW: Track current report doc id so we can always release the "processing" lock on any failure.
    uploaded_report_id = None

    try:
        # load the latest report doc, with process True
        uploaded_files_obj = await db_conn["blood_tests"].find_one(
            {"user_id": user_id, "processing": True},
            {"files": 1},
            sort=[("_id", -1)]
        )
        
        # ✅ NEW: Handle "no pending report" case gracefully (prevents KeyError and stuck processing state)
        if not uploaded_files_obj:
            logger.warning("No pending processing report found for user")
            return Response(success=0, message="No report found")

        # ✅ NEW: Save id for later cleanup/unlock in any failure/exception path
        uploaded_report_id = uploaded_files_obj["_id"]

        # ✅ NEW: Safer access to files list (avoid KeyError)
        uploaded_files = uploaded_files_obj.get("files", [])
        logger.info(f"Total files uploaded by user: {len(uploaded_files)}")
        
        logger.info("Sending blood report files to GPT assistant")
            
        # create/update blood_type thread
        curr_thread: dict = await db_conn["threads"].find_one_and_update(
            {"user_id": user_id, "thread_type": "blood_test"},
            {"$set": {"updated_at": int(time() * 1000)}},
            projection={"thread_id": 1}
        )
        user_thread = curr_thread.get("thread_id")

        # ✅ NEW: If there is no thread, fail gracefully AND unlock processing.
        if not user_thread:
            await db_conn["blood_tests"].update_one(
                {"_id": uploaded_report_id},
                {"$set": {"status": "failed", "processing": False}}
            )
            await send_whatsapp_msg_worker(
                curr_msg.mobile_number, service_unavailable,
                conversation_id=conversation_id, msg_type="answer", 
                msg_category="blood_test", sender_id="server", 
                sender_role="server", receiver_id=user_id, 
                user_id=user_id, db_conn=db_conn,
                store_as_last=True, 
            )
            return Response(success=1)
            
        binary_file_response: Response =  await get_binary_files(uploaded_files)

        if not binary_file_response.success:
            await db_conn["blood_tests"].update_one(
                {"_id": uploaded_report_id},
                # ✅ NEW: Also release processing lock on failure
                {"$set": {"status": "failed", "processing": False}}
            )

            await send_whatsapp_msg_worker(
                curr_msg.mobile_number, service_unavailable,
                conversation_id=conversation_id, msg_type="answer", 
                msg_category="blood_test", sender_id="server", 
                sender_role="server", receiver_id=user_id, 
                user_id=user_id, db_conn=db_conn,
                store_as_last=True, 
            )
            return Response(success=1)

        files_data = binary_file_response.data["files_data"]

        upload_file_response: Response = await upload_file(user_thread, files_data)
        if not upload_file_response.success:
            await db_conn["blood_tests"].update_one(
                {"_id": uploaded_report_id},
                # ✅ NEW: Also release processing lock on failure
                {"$set": {"status": "failed", "processing": False}}
            )
            await send_whatsapp_msg_worker(
                curr_msg.mobile_number, service_unavailable,
                conversation_id=conversation_id, msg_type="answer", 
                msg_category="blood_test", sender_id="server", 
                sender_role="server", receiver_id=user_id, 
                user_id=user_id, db_conn=db_conn,
                store_as_last=True, 
            )
            return Response(success=1)

        # ✅ NEW: Keep a raw assistant text (without quick_menu) for reliable checks
        assistant_response_text = upload_file_response.data["assistant_response"]
        assistant_response = f"{assistant_response_text}{quick_menu}"
        assistant_upload_file_ids = upload_file_response.data["file_ids"]
        
        asyncio.create_task(
            send_whatsapp_msg_worker(
                curr_msg.mobile_number, assistant_response,
                conversation_id=conversation_id, msg_type="answer", 
                msg_category="blood_test", sender_id="server", 
                sender_role="server", receiver_id=user_id, 
                user_id=user_id, db_conn=db_conn,
                store_as_last=True, 
            )
        )

        logger.info("updating the status of the report")
        
        # ✅ NEW: Check success signal in the raw text (not with quick_menu appended)
        if "Excellent! I" in assistant_response_text:
            # wait for 1 sec before sending the next question
            await asyncio.sleep(1)
            # send context questions
            context_response = ("Thanks! I’ve looked through your results and I’d love to offer insights tailored just for you. 📊\n\n"
            "To do that more effectively, it would help to know a bit more about your current context — but please feel free to share only what you're comfortable with:\n\n"
            "1️⃣ What's your age? (This can help interpret your values more accurately.)\n"
            "2️⃣ Are you currently taking any medications or supplements?\n"
            "3️⃣ Do you have any specific health goals or concerns in mind?\n"
            "4️⃣ How have you been feeling recently — in terms of energy, sleep, or mood?\n\n"
            "👉 No pressure to answer everything — even one or two points will help. Just share whatever feels most relevant to you. 💬"
            )

            asyncio.create_task(
                send_whatsapp_msg_worker(
                    curr_msg.mobile_number, f"{context_response}{quick_menu}",
                    conversation_id=conversation_id, msg_type="answer", 
                    msg_category="blood_test", sender_id="server", 
                    sender_role="server", receiver_id=user_id, 
                    user_id=user_id, db_conn=db_conn,
                    store_as_last=True
                )
            )
        
            await db_conn["blood_tests"].update_one(
                {"_id": uploaded_report_id},
                # ✅ NEW: mark success AND release processing lock
                {"$set": {"status": "success", "assistant_file_ids": assistant_upload_file_ids, "processing": False}}
            )
            return Response(success=1)

        # ✅ NEW: If assistant didn’t confirm success, mark as awaiting_valid_file AND unlock.
        # update the thread, to remove any failed file updates
        # thread_obj_id = curr_thread["_id"]
        # await refresh_token(thread_obj_id, user_thread, "blood_test", db_conn)
    
        await db_conn["blood_tests"].update_one(
            {"_id": uploaded_report_id},
            {"$set": {"status": "failed", "processing": False}}
        )
        return Response(success=1)
    
    except Exception as e:
        tb_str = traceback.format_exc()
        logger.error(f"Error while handling user's answer to question: {e}\n{tb_str}")

        # ✅ NEW: Best-effort unlock in case of unexpected crash
        if uploaded_report_id:
            try:
                await db_conn["blood_tests"].update_one(
                    {"_id": uploaded_report_id},
                    {"$set": {"processing": False}}
                )
            except Exception:
                # swallow any secondary error to not mask the original
                pass

        return Response(message=f"Error while handling user's answer to question: {e}", error_code="10")


#################################### file level testing #############################################
async def tester():

    # response = await upload_pdf_to_airtable(media_url="https://api.twilio.com/2010-04-01/Accounts/ACdc102c37053e60963c57e5f48c7db8d9/Messages/MMe68dac9f8f07cce146bd4250e5ef6fd1/Media/ME9318166f06d9c4b8d482e400cd952073")
    # print(response)
    # response = await get_binary_file("http://127.0.0.1:8000/files/sample_blood_report.pdf")


    # msg = TwilioMessage(message="", 
    #                     mobile_number="+923067494083",
    #                     media_content_type="application/pdf",
    #                     media_url="https://api.twilio.com/2010-04-01/Accounts/ACdc102c37053e60963c57e5f48c7db8d9/Messages/MM1e93b70cfd3426059a6f587042d4fcae/Media/ME03edbe9c125dc7731ba732ee32c76c88"
    #                     )
    db_conn = await get_db_conn()
    # response = await handle_blood_test_analysis(
    #     user_id="686f914be607351d5b1ced56", 
    #     conversation_id="686f9154e607351d5b1ced57", 
    #     report_doc_id="687f43847c5e37d1f3ff4789", 
    #     db_conn=db_conn,
    #     mobile_number="+923067494083",
    # )
    # print(response)


if __name__ == "__main__":
    # message = TwilioMessage(message="I am having intense pain in chest with headache", mobile_number="+923067494083")
    # response = asyncio.run(handle_ask_question(message, "685a4a48416646735d014016","685a9d37768c2234233fffe0"))
    # print(response)

    asyncio.run(tester())
