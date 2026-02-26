import asyncio
from datetime import datetime
import sys
from pathlib import Path
from time import time
import traceback
from motor.motor_asyncio import AsyncIOMotorDatabase

try:
    from models.response import Response
    from logging_config import logger
    from utils.whatsapp_msgs import *
    from models.twilio import TwilioMessage
    from utils.store_new_message import store_new_message
    from features.twilio_feature.handle_blood_report.upload_report_files_gpt import upload_files_assistant
    from features.twilio_feature.send_whatsapp_msg import send_whatsapp_msg_worker

except ImportError:
    # for single file run
    # root path of the project
    project_root = Path().resolve()
    sys.path.append(str(project_root))

    from models.response import Response
    from logging_config import logger
    from utils.whatsapp_msgs import *
    from models.twilio import TwilioMessage
    from utils.store_new_message import store_new_message
    from features.twilio_feature.send_whatsapp_msg import send_whatsapp_msg_worker
    from features.twilio_feature.handle_blood_report.upload_report_files_gpt import upload_files_assistant


async def checking_and_uploading_media(curr_msg: TwilioMessage, conversation_id: str, user_id: str, report_doc_id, db_conn: AsyncIOMotorDatabase, created_at: int = 0):

    logger.info(f"Checking and uploading report media files to GPT assistant")

    try:
        if int(time() * 1000) - created_at > 60000:
                new_report_obj = await db_conn["blood_tests"].insert_one(
                    {"user_id": user_id,
                    "mobile_number": curr_msg.mobile_number,
                    "status": "in_progress",
                    "assistant_file_ids": [],
                    "context": False,
                    "analysis": False,
                    "delivered": False,
                    "deep_dive": False,
                    "support": False,
                    "files": [{"url": curr_msg.media_url, "type": curr_msg.media_type}],
                    "timestamp": int(time() * 1000),
                    "date_time": datetime.now(),
                    "processing": False  # flag to prevent duplicate background task
                    }
                )
                report_doc_id = new_report_obj.inserted_id

        else:  
            await db_conn["blood_tests"].update_one(
                {"_id": report_doc_id },
                {
                    "$push": {"files": {"url": curr_msg.media_url, "type": curr_msg.media_type}},
                }
            )

        # Try to acquire processing lock
        updated = await db_conn["blood_tests"].find_one_and_update(
            {"_id": report_doc_id, "processing": False},
            {"$set": {"processing": True}}
        )

        if updated:
            logger.info("Running a background task")
            asyncio.create_task(upload_files_assistant(curr_msg, conversation_id, user_id))

            # store report doc id into message history
            await store_new_message(conversation_id=conversation_id, msg=f"User uploaded blood test result doc {report_doc_id}",
                                msg_type="answer", msg_category="blood_test",
                                sender_id=user_id, sender_role="patient",
                                receiver_id="server", user_id=user_id,
                                # store_as_last=True, 
                                db_conn=db_conn
                            )

            logger.info("Sending instant response to user")
            instant_response = f"{blood_report_immediate_rely}{quick_menu}"
            # immediate_message = TwilioMessage(message=instant_response, mobile_number=curr_msg.mobile_number)
            asyncio.create_task(
                send_whatsapp_msg_worker(
                    curr_msg.mobile_number, instant_response,
                    conversation_id=conversation_id, msg_type="answer", 
                    msg_category="blood_test", sender_id="server", 
                    sender_role="server", receiver_id=user_id, 
                    user_id=user_id, db_conn=db_conn,
                    store_as_last=True, 
                )
            )
        
        return Response(success=1)
        
    except Exception as e:
        tb_str = traceback.format_exc()
        exception_response = Response(message=f"Error while managin report media: {e}", error_code="10")
        logger.error(f"{exception_response.message}\n{tb_str}")
        return exception_response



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
    # db_conn = await get_db_conn()
    # response = await handle_blood_test_analysis(
    #     user_id="686f914be607351d5b1ced56", 
    #     conversation_id="686f9154e607351d5b1ced57", 
    #     report_doc_id="687f43847c5e37d1f3ff4789", 
    #     db_conn=db_conn,
    #     mobile_number="+923067494083",
    # )
    # print(response)
    pass


if __name__ == "__main__":
    # message = TwilioMessage(message="I am having intense pain in chest with headache", mobile_number="+923067494083")
    # response = asyncio.run(handle_ask_question(message, "685a4a48416646735d014016","685a9d37768c2234233fffe0"))
    # print(response)

    asyncio.run(tester())
