from twilio.rest import Client
from config import Twilio


# Twilio setup
twilio_client = Client(Twilio.TWILIO_ACCOUNT_SID, Twilio.TWILIO_AUTH_TOKEN)
twilio_phone = Twilio.TWILIO_WHATSAPP_NUMBER