from fastapi import APIRouter, Request, Query
from utils.decorators import verify_jwt_token
from .get_all_bugs import get_all_reports_function

router = APIRouter()


@router.get("")
@verify_jwt_token
async def get_bugs(request: Request, page: int = Query(default=1, description="page no start from 1, for pagination")):
    return await get_all_reports_function(page)


