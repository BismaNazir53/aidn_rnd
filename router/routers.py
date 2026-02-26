from fastapi import APIRouter
from features.twilio_feature.routes import router as twilio_router
from frontend.auth.routes import router as auth_router


api_router = APIRouter()
api_router.include_router(twilio_router, prefix="/twilio", tags=["Twilio"])
api_router.include_router(auth_router, prefix="/auth", tags=["Auth"])