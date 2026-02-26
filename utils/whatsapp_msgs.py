"""
twilio's XML format whatsapp message formats
"""

terms_and_conditions_pdf = "Terms_of_Use_Consent.pdf"


pdf_url  = f"https://one5health-4ec97232f870.herokuapp.com/files/{terms_and_conditions_pdf}"


# intitial_message = f"""
#                 <?xml version="1.0" encoding="UTF-8"?>
#                 <Response>
#                 <Message>
#                     <Body>
#                         Hi 👋 I’m AIDN, your personal health assistant. I’m here to help you make sense of your blood data and support your health goals, step by step.\nBefore we begin, I need to send you our Terms of Use and Consent Form so you know exactly how we handle your data with care\nPlease type “I AGREE” to accept, OR “REJECT” to reject the terms and conditions.
#                     </Body>
#                     <Media>{pdf_url}</Media>
#                 </Message>
#                 </Response>
#                 """

intitial_message = f"""
        <?xml version="1.0" encoding="UTF-8"?>
        <Response>
            <Message>
                <Body>
                    Hi 👋 I’m AIDN by One5 Health, your personal health assistant.  

I'm here to collect important medical and lifestyle information from you ahead of your upcoming appointment. I will ensure this is passed to your doctor so they can get to know you better prior to your appointment.

📄 Before we begin, I need to share our *Terms of Use* and *Consent Form* so you know exactly how we handle your data with care.  

✅ Please type *"I AGREE"* to accept  
❌ Or type *"REJECT"* to decline the terms and conditions.
                </Body>
                <Media>{pdf_url}</Media>
            </Message>
        </Response>
        """

profile_deleted = "Your profile details are deleted successfully!"
onboarding_reset = "♻️ Your onboarding has been reset. You can restart anytime."
bug_reported = "Thanks a ton for spotting this! 🌟 Your keen eye really helps us make the beta better 🐛💛\nOur team will look into it, and they might reach out to you for more details 📝\nWe truly appreciate your support and involvement 🙌🚀"
confirmation_welcome = "I will ask you a few questions about your health and your lifestyle so I can update your doctor.\n\nℹ️ Tip: To see what I can help with at any time, just type *Ask AIDN*."
# main_menu_string = "Hey there 👋 I’m AIDN by One5 Health — your personal health assistant. Think of me as your partner in making smarter, more personalized decisions about your health and energy.\n\nWhere would you like to start today?\n\n1️⃣ ​Upload your blood test\n2️⃣​ Tell me about your health goals\n3️⃣​ Ask a health question\n\n(You can reply with a number or type your request)\n\nFeel free to type *Ask AIDN* anytime to return here."
main_menu_string = "Hey there 👋 I’m AIDN by One5 Health — your personal health assistant. Think of me as your partner in making smarter, more personalized decisions about your health and energy.\n\nWhere would you like to start today?\n\n1️⃣ Ask a health question\n\n2️⃣​ No, I don't have any question at the moment. \n\n (You can reply with a number or type your request)\n\nFeel free to type *Ask AIDN* anytime to return here."
no_questions_response = '''No problem at all.
Feel free to send me a voice note or text anytime — I’m always here.'''
more_than_one_msg = "Got it — just a moment while I finish the previous step. \n Please try to wrap things up in one message for better user experience."
menu_without_onboarding_string = "Hey there 👋 I’m AIDN by One5 Health — your personal health assistant. Think of me as your partner in making smarter, more personalized decisions about your health and energy.\n\nWhere would you like to start today?\n\n1️⃣ ​Upload your blood test\n2️⃣​ Tell me about your health goals\n3️⃣​ Ask a health question\n\n(You can reply with a number or type your request)\n\nFeel free to type *Ask AIDN* anytime to return here."
coming_soon = "COMING SOON... This feature is not available at the moment.\n"
quick_menu = "\n\nFeel free to type *Ask AIDN* anytime to return to the main menu."
service_unavailable = f"We are really sorry for the inconvience, Our service is currently busy.\nPlease try after some time. Thank you for the understanding. 😊{quick_menu}" 


############################################## BLOOD REPORT MESSAGES ####################################

class BloodTestMessages:
    menu_selection = """Hey! 👋\n\nI'm excited to help you understand what your blood work is really telling you about your health. I take a functional medicine approach, which means I look at your results to help you feel your absolute best - not just check if you're 'normal.'\n\nMy goal is to spot opportunities to optimize your energy, mood, and overall wellness before any issues develop. Think of it as preventive health coaching based on your unique biology.\n\nJust send me clear photos or a PDF of your recent blood test results, and I'll create a personalized report showing:\n• What your numbers mean for YOU specifically\n• Areas where you're already doing great\n• Simple steps to optimize anything that could be better\n\nYour health information is completely private and secure. Ready to dive in? Send those results whenever you're ready! 📊"""

blood_report_analysis_instant_response = "I'm diving deep into your results now! 🧬\n\nHere's what I'm analyzing for you:\n- How your markers compare to optimal (not just normal) ranges\n- Patterns that might affect your energy and wellness\n- Specific recommendations based on your goals\n\nThis takes about 2-3 minutes. While you wait, did you know that many 'normal' lab ranges are actually based on sick populations? I focus on what's optimal for YOU! ✨"
blood_report_immediate_rely = "Perfect! I've got your blood work 📋 \n\nGive me just a moment to read through everything... I'm looking at all your markers to make sure I can give you the most complete analysis possible.\n\nThis usually takes about 30-60 seconds ⏱️"
warning_about_consent_not_accpeted = "You haven’t accepted our Terms and Conditions yet.\nPlease review and accept them to proceed.\nIf you’ve changed your mind and would like to begin again, simply reply with “START OVER” and we’ll start fresh."


def get_xml_response(question):
    return f"""
            <?xml version="1.0" encoding="UTF-8"?>
            <Response>
            <Message>
                <Body>
                    {question}
                </Body>
            </Message>
            </Response>
            """
