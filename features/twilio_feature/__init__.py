from twilio.rest import Client
from config import Twilio


twilio_client = Client(Twilio.TWILIO_ACCOUNT_SID, Twilio.TWILIO_AUTH_TOKEN)
