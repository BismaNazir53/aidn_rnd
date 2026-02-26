import asyncio
import sys
from pathlib import Path
import traceback
from fastapi.responses import Response as FastAPIResponse
from motor.motor_asyncio import AsyncIOMotorDatabase

try:
    from models.response import Response
    from logging_config import logger
    from utils.whatsapp_msgs import *
    from models.twilio import TwilioMessage
    from features.twilio_feature.handle_blood_report.handle_media_upload import checking_and_uploading_media
    from features.twilio_feature.handle_blood_report.handle_report_context import handle_report_context
    from features.twilio_feature.handle_blood_report.handle_report_delivery import handle_report_delivery
    from features.twilio_feature.handle_blood_report.handle_report_deep_dive import handle_report_deep_dive
    from features.twilio_feature.handle_blood_report.handle_report_support import handle_report_support


except ImportError:
    # for single file run
    # root path of the project
    project_root = Path().resolve()
    sys.path.append(str(project_root))

    from models.response import Response
    from logging_config import logger
    from utils.whatsapp_msgs import *
    from models.twilio import TwilioMessage
    from features.twilio_feature.handle_blood_report.handle_media_upload import checking_and_uploading_media
    from features.twilio_feature.handle_blood_report.handle_report_context import handle_report_context
    from features.twilio_feature.handle_blood_report.handle_report_delivery import handle_report_delivery
    from features.twilio_feature.handle_blood_report.handle_report_deep_dive import handle_report_deep_dive
    from features.twilio_feature.handle_blood_report.handle_report_support import handle_report_support


async def handle_upload_blood_test(curr_msg: TwilioMessage, conversation_id: str, user_id: str, db_conn: AsyncIOMotorDatabase):

    logger.info(f"analyzing user's blood report")

    try:
        
        # Get latest report doc if present, sorted by timestamp
        curr_user_latest_report_doc: dict | None = await db_conn["blood_tests"].find_one(
            {"user_id": user_id},
            sort=[("timestamp", -1)]
        )
        report_doc_id = None
        created_at =  0

        if curr_user_latest_report_doc:
            report_doc_id = curr_user_latest_report_doc.get("_id")
            # if curr_user_latest is None, new user, 
            created_at = curr_user_latest_report_doc.get("timestamp", 0)

        # check user upload a media file
        if curr_msg.media_url:
            return await checking_and_uploading_media(
                curr_msg=curr_msg,
                conversation_id=conversation_id,
                user_id=user_id,
                db_conn=db_conn,
                created_at=created_at,
                report_doc_id=report_doc_id
            )
        
        # after report upload and processing is complete
        elif curr_user_latest_report_doc and curr_user_latest_report_doc.get("status") == "success" and not curr_user_latest_report_doc.get("context"):
            logger.info("Managing context phase")

            return await handle_report_context(
                curr_msg=curr_msg,
                conversation_id=conversation_id,
                user_id=user_id,
                report_doc_id=report_doc_id,
                db_conn=db_conn
            )
        
        # handle delivery method acceptance
        elif curr_user_latest_report_doc and curr_user_latest_report_doc.get("analysis") and not curr_user_latest_report_doc.get("delivered", False):
            logger.info("managing delivery methods")

            return await handle_report_delivery(
                curr_msg=curr_msg,
                conversation_id=conversation_id,
                user_id=user_id,
                report_doc=curr_user_latest_report_doc,
                db_conn=db_conn
            )            

        elif curr_user_latest_report_doc and curr_user_latest_report_doc.get("delivered") and not curr_user_latest_report_doc.get("deep_dive", False):
            # go to delivery workflow
            logger.info("handling deep dive of the report")

            return await handle_report_deep_dive(
                curr_msg=curr_msg,
                conversation_id=conversation_id,
                user_id=user_id,
                report_doc_id=report_doc_id,
                db_conn=db_conn
            )
        
        elif curr_user_latest_report_doc and curr_user_latest_report_doc.get("deep_dive"):
            # go to delivery workflow
            logger.info("handling support section of the report")

            return await handle_report_support(
                curr_msg=curr_msg,
                conversation_id=conversation_id,
                user_id=user_id,
                report_doc_id=report_doc_id,
                db_conn=db_conn
            )

        return_rely = "It looks like the file format isn’t supported 📝. Could you please upload a PDF/image file 😊"
        return Response(success=1, data={"reply": FastAPIResponse(content=get_xml_response(f"{return_rely}{quick_menu}"), media_type="application/xml")})
        
    except Exception as e:
        tb_str = traceback.format_exc()
        exception_response = Response(message=f"Error while handling user's answer to question: {e}", error_code="10")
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