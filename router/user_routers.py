from fastapi import APIRouter
# --- User Routers ---
from frontend.user.messages.routes import router as user_messages_router
from frontend.user.onboarding.routes import router as user_onboarding_router
from frontend.user.blood_report.routes import router as user_blood_report_router
from frontend.user.health_goal.routes import router as user_health_goals_router
from frontend.user.health_data.routes import router as user_health_data_router
from frontend.user.doctor_outbound.routes import router as user_doctor_outbound_router
from frontend.admin.review_intake.routes import router as user_review_intake_router

user_api_router = APIRouter()

# =============================
#          USER ROUTES
# =============================
user_api_router.include_router(user_messages_router, prefix="/user/messages", tags=["User Messages"])
user_api_router.include_router(user_onboarding_router, prefix="/user/onboarding", tags=["User Onboarding"])
user_api_router.include_router(user_blood_report_router, prefix="/user/blood_report", tags=["User Blood Reports"])
user_api_router.include_router(user_health_data_router, prefix="/user/health_data", tags=["User Health Data"])
user_api_router.include_router(user_health_goals_router, prefix="/user/health_goals", tags=["User Health Goals"])
user_api_router.include_router(user_doctor_outbound_router, prefix="/user/doctor_outbound", tags=["User Doctor Outbound"])
user_api_router.include_router(user_review_intake_router, prefix="/user/review_intake", tags=["User Review Intake"])