from fastapi import APIRouter, Request
from .download_onboarding_data import get_user_onboarding_data_for_pdf
from utils.decorators import verify_jwt_token
from fastapi import Query
router = APIRouter()

@router.get("/onboarding")
@verify_jwt_token
async def get_user_onboarding_data(request: Request,
    id: str = Query(...)):
    return await get_user_onboarding_data_for_pdf(id)
