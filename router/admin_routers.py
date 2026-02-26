from fastapi import APIRouter
from frontend.admin.user.routes import router as admin_user_router
from frontend.admin.messages.routes import router as admin_messages_router
from frontend.admin.onboarding.routes import router as admin_onboarding_router
from frontend.admin.blood_report.routes import router as admin_blood_report_router
from frontend.admin.health_goal.routes import router as admin_health_goals_router
from frontend.admin.health_data.routes import router as admin_health_data_router
from frontend.admin.doctor_outbound.routes import router as admin_doctor_outbound_router
from frontend.admin.report_bug.routes import router as admin_report_bug_router
from frontend.admin.review_intake.routes import router as admin_review_intake_router
from frontend.admin.refresh_summaries.routes import router as admin_refresh_summaries_router
from frontend.admin.download_data.routes import router as admin_get_download_data_router 

admin_api_router = APIRouter()
# =============================
#         ADMIN ROUTES
# =============================
admin_api_router.include_router(admin_user_router, prefix="/admin/user", tags=["Admin User"])
admin_api_router.include_router(admin_messages_router, prefix="/admin/messages", tags=["Admin Messages"])
admin_api_router.include_router(admin_onboarding_router, prefix="/admin/onboarding", tags=["Admin Onboarding"])
admin_api_router.include_router(admin_blood_report_router, prefix="/admin/blood_report", tags=["Admin Blood Reports"])
admin_api_router.include_router(admin_health_data_router, prefix="/admin/health_data", tags=["Admin Health Data"])
admin_api_router.include_router(admin_health_goals_router, prefix="/admin/health_goals", tags=["Admin Health Goals"])
admin_api_router.include_router(admin_doctor_outbound_router, prefix="/admin/doctor_outbound", tags=["Admin Doctor Outbound"])
admin_api_router.include_router(admin_report_bug_router, prefix="/admin/report_bug", tags=["Admin Report Bug"])
admin_api_router.include_router(admin_review_intake_router, prefix="/admin/review_intake", tags=["Admin Review Intake"])
admin_api_router.include_router(admin_refresh_summaries_router, prefix="/admin/refresh_summaries", tags=["Admin Refresh Summaries"])
admin_api_router.include_router(admin_get_download_data_router, prefix="/admin/download_data", tags=["Admin Get Download Data"])