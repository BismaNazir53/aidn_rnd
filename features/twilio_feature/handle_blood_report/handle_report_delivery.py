import asyncio
from datetime import datetime
import sys
from pathlib import Path
import traceback
import re
from bson import ObjectId
from fastapi.responses import Response as FastAPIResponse
from motor.motor_asyncio import AsyncIOMotorDatabase

try:
    from models.response import Response
    from logging_config import logger
    from utils.whatsapp_msgs import *
    from models.twilio import TwilioMessage
    from utils.store_new_message import store_new_message
    from features.twilio_feature.send_whatsapp_msg import send_whatsapp_msg_worker
    from utils.create_pdf import generate_pdf_and_upload
    from utils.create_pdf import generate_pdf, upload_to_s3
    from utils.send_email import send_email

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
    from utils.create_pdf import generate_pdf, upload_to_s3
    from utils.create_pdf import generate_pdf_and_upload
    from utils.send_email import send_email


async def handle_report_delivery(curr_msg: TwilioMessage, conversation_id: str, user_id: str, report_doc: dict, db_conn: AsyncIOMotorDatabase):
    # go to delivery workflow
    logger.info("managing delivery methods")

    try:
        curr_user_latest_report_doc = report_doc
        report_doc_id = curr_user_latest_report_doc.get("_id")
    
        # check if user's message is 'here', update delivered and send respons to whatsapp
        curr_message_lower = curr_msg.message.lower().strip()

        # --- Minimal addition: explicit "cancel" handling ---
        if curr_message_lower == "cancel":
            logger.info("Canceling report delivery as per the user's request")
            ack = "Okay, I won't send the report right now. ✅"
            await store_new_message(
                msg=ack,
                conversation_id=conversation_id,
                msg_type="answer",
                msg_category="blood_test",
                sender_id="server",
                sender_role="server",
                receiver_id=user_id,
                user_id=user_id,
                db_conn=db_conn,
                store_as_last=True,
            )
            await db_conn["blood_tests"].update_one(
                {"_id": report_doc_id},
                {"$set": {"delivered": True}}
            )

            return Response(
                success=1,
                data={
                    "reply": FastAPIResponse(
                        content=get_xml_response(f"{ack}{quick_menu}"),
                        media_type="application/xml"
                    )
                }
            )

        delivery_method = curr_user_latest_report_doc.get("delivery_method")
        # check if delevery method is selected
        if delivery_method:
            if delivery_method == "whatsapp":
                
                YES_SEND_HERE = {"yes send it here", "yes, send it here", "yes send here", "yes, send here", "send it here", "send here", "send it here", "yes", "yup", "yeah", "here"}

                if curr_message_lower.strip() in YES_SEND_HERE: # confirmation
                    user_report = curr_user_latest_report_doc.get("final_report", {})
                    pdf_response: Response = await generate_pdf_and_upload(user_report, str(user_id))
                    signed_url = pdf_response.data.get("url")

                    await db_conn["blood_tests"].update_one(
                        {"_id": report_doc_id},
                        {"$set": {"delivered": True, "s3_path": signed_url}}
                    )

                    temp_response = f"This is your final analysed report.\n\nWould you like to dive deep into your report\n\nType *deep dive* to start.{quick_menu}"
                    # await send_whatsapp_msg_worker(final_message, pdf_path=signed_url)

                    await send_whatsapp_msg_worker(
                        curr_msg.mobile_number, temp_response, pdf_path=signed_url,
                        conversation_id=conversation_id, msg_type="answer", 
                        msg_category="blood_test", sender_id="server", 
                        sender_role="server", receiver_id=user_id, 
                        user_id=user_id, db_conn=db_conn,
                        store_as_last=True,
                    )
                    
                    return Response(success=1)
                
                return_rely = "It looks like you have not confirmed your delivery method, kindly choose one 😊"
                return Response(success=1, data={"reply": FastAPIResponse(content=get_xml_response(f"{return_rely}{quick_menu}"), media_type="application/xml")})
        
            elif delivery_method == "email":
                email_address = curr_msg.message
                EMAIL_REGEX = re.compile(
                    r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$"
                )
                valid_email = bool(EMAIL_REGEX.match(email_address))
                if not valid_email:
                    email_not_valid_response = f"Email format is not valid, please type a valid email again{quick_menu}"
                    await store_new_message(
                        msg=email_not_valid_response, conversation_id=conversation_id, msg_type="answer", 
                        msg_category="blood_test", sender_id="server", 
                        sender_role="server", receiver_id=user_id, 
                        user_id=user_id, db_conn=db_conn,
                        store_as_last=True,
                    )
                    return Response(success=1, data={"reply": FastAPIResponse(content=get_xml_response(email_not_valid_response), media_type="application/xml")})
                
                user_report = curr_user_latest_report_doc.get("final_report", {})    
                pdf_response: Response = await generate_pdf(blood_report=user_report)
                pdf_bytes = pdf_response.data["pdf_bytes"]
                await upload_to_s3(pdf_bytes, user_id)
                await send_email(email_address, "", pdf_bytes)

                await db_conn["users"].update_one(
                    {"_id": ObjectId(user_id)},
                    {"$set": {"email": email_address}}
                )
                await db_conn["blood_tests"].update_one(
                    {"_id": report_doc_id},
                    {"$set": {"delivered": True}}
                )
                # human readable date now
                key_opportunities = "\n".join(user_report.get("optimization_opportunities", []))

                # readable_date = datetime.now().strftime("%B %d, %Y %I:%M %p")
                temp_response = f"Got it! I'm sending your detailed blood analysis report to: {email_address} 📧\n\nYou should receive it within the next 2-3 minutes. The subject line will be: 'Your Personalized Blood Analysis Report'\n\nWhile you're waiting, here's your key takeaway:\n{key_opportunities}\n\nCheck your email and let me know if you have any questions about the report! I'm here to help you understand everything. 💪\n\nType *deep dive* to start.\n\nFeel free to type *Ask AIDN* anytime to return to the main menu."
                
                await store_new_message(
                        msg=temp_response, conversation_id=conversation_id, msg_type="answer", 
                        msg_category="blood_test", sender_id="server", 
                        sender_role="server", receiver_id=user_id, 
                        user_id=user_id, db_conn=db_conn,
                        store_as_last=True,
                    )
                
                return Response(success=1, data={"reply": FastAPIResponse(content=get_xml_response(temp_response), media_type="application/xml")})
            
            unconfimed_delivery_method = f"You did not confirm your delivery method. Kindly confirm it{quick_menu}"
            await store_new_message(
                    msg=unconfimed_delivery_method, conversation_id=conversation_id, msg_type="answer", 
                    msg_category="blood_test", sender_id="server", 
                    sender_role="server", receiver_id=user_id, 
                    user_id=user_id, db_conn=db_conn,
                    store_as_last=True,
                )
            return Response(success=1, data={"reply": FastAPIResponse(content=get_xml_response(unconfimed_delivery_method), media_type="application/xml")})

        elif curr_message_lower == "here":
            await db_conn["blood_tests"].update_one(
                {"_id": report_doc_id},
                {"$set": {"delivery_method": "whatsapp"}}
            )
            confirmation_message = "Perfect! I'll send your detailed analysis right here 📱\n\nJust to confirm: you understand that WhatsApp isn't HIPAA-compliant, but you're comfortable receiving your health information this way?\n\nReply *Yes, send it here* to confirm, and I'll share your complete report! 📊"
            
            await store_new_message(
                    msg=confirmation_message, conversation_id=conversation_id, msg_type="answer", 
                    msg_category="blood_test", sender_id="server", 
                    sender_role="server", receiver_id=user_id, 
                    user_id=user_id, db_conn=db_conn,
                    store_as_last=True,
                )
            return Response(success=1, data={"reply": FastAPIResponse(content=get_xml_response(f"{confirmation_message}{quick_menu}"), media_type="application/xml")})
            
        elif curr_message_lower == "email":
            await db_conn["blood_tests"].update_one(
                {"_id": report_doc_id},
                {"$set": {"delivery_method": "email"}}
            )
            confirmation_message = "Smart choice going with the secure email option! 📧\n\nWhat email address should I send your detailed blood analysis to?\n\nJust type your email address and I'll send your comprehensive report within the next few minutes. You'll get:\n- Complete analysis of all your markers\n- Personalized recommendations \n- Action plan with timelines\n- Resources for next steps\n\nThe email will come from: *reports@[yourdomain].com* 📬"
            await store_new_message(
                    msg=confirmation_message, conversation_id=conversation_id, msg_type="answer", 
                    msg_category="blood_test", sender_id="server", 
                    sender_role="server", receiver_id=user_id, 
                    user_id=user_id, db_conn=db_conn,
                    store_as_last=True,
                )
            
            return Response(success=1, data={"reply": FastAPIResponse(content=get_xml_response(f"{confirmation_message}{quick_menu}"), media_type="application/xml")})

        return_rely = "It looks like you have not selected any delivery method, kindly choose one 😊"

        logger.info(f"storing blood report to DB")            
        await store_new_message(
                    msg=return_rely, conversation_id=conversation_id, msg_type="answer", 
                    msg_category="blood_test", sender_id="server", 
                    sender_role="server", receiver_id=user_id, 
                    user_id=user_id, db_conn=db_conn,
                    store_as_last=True,
                )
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