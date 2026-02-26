from fastapi import APIRouter, Request, Query
from .search_users import search_users_function
from .get_user_details import get_user_details_function
from utils.decorators import verify_jwt_token


router = APIRouter()


@router.get("/search")
@verify_jwt_token
async def search_users(request: Request, query: str = Query(default=""), page: int = Query(default=1)):
    return await search_users_function(query, page)


@router.get("/details")
@verify_jwt_token
async def get_user_details(request: Request, id: str = Query()):
    return await get_user_details_function(id)

