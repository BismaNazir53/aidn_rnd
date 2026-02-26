"""
Configuration file for entire Project.
"""

from os import getenv
from dotenv import load_dotenv

load_dotenv()

class MongoDB:
    MONGODB_URI = getenv("MONGO_URI")

    MONGODB_DB_NAME = getenv("MONGODB_DB_NAME", "one5health")


class Auth:
    # Auth configs
    SECRET_KEY = "0fd4689fe50a1bdd2537ef3165f0bd56e14b4e39c0bd92ab5c47eb968d9666d1"
    ALGORITHM = "HS256"
    ACCESS_TOKEN_EXPIRE_HOURS = 10


class Twilio:
    TWILIO_ACCOUNT_SID = getenv("TWILIO_ACCOUNT_SID")
    TWILIO_AUTH_TOKEN = getenv("TWILIO_AUTH_TOKEN")
    TWILIO_WHATSAPP_NUMBER = getenv("TWILIO_WHATSAPP_NUMBER")

class OpenAi:
    api_key = getenv("OPENAI_API_KEY") 
    
# NEW: Buffer for session window (milliseconds). Default: 10 minutes.
# BUFFER_MS=300000 for 5 minutes
# BUFFER_MS=18000000 for 5 hrs
class Buffer:
    VALUE_MS = int(getenv("BUFFER_MS", "604800000"))

    