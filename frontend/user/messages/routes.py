from fastapi import APIRouter, Request, Query
from .get_all_messages import get_all_messages_function
from utils.decorators import verify_jwt_token


router = APIRouter()


@router.get("/get")
@verify_jwt_token
async def get_messages(request: Request, mobile_number: str = Query(default="", description="Mobile number of the user"), page: int = Query(default="", description="page no start from 1, for pagination")):
    return await get_all_messages_function(mobile_number, page)


