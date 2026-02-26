from fastapi import APIRouter, Request, Query
from .get_analysis import get_detailed_analysis_function
from utils.decorators import verify_jwt_token

router = APIRouter()

@router.get("")
@verify_jwt_token
async def get_detailed_analysis(request: Request, user_id: str = Query(default="", description="user id")):
    return await get_detailed_analysis_function(user_id)

