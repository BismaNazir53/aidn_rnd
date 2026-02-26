import math
from pathlib import Path
import sys
import asyncio
import re
from fastapi.responses import JSONResponse


try:
    from models.response import Response
    from db import get_db_conn
    from logging_config import logger


except ImportError:
    # for single file run
    # root path of the project
    project_root = Path().resolve()
    sys.path.append(str(project_root))

    from models.response import Response
    from db import get_db_conn
    from logging_config import logger


file_error_code = "13"


def remove_special_chars(s: str) -> str:
    """
    Remove all characters except letters, digits, and spaces from the input string.
    """
    # [^A-Za-z0-9 ]+ matches any character that is NOT A–Z, a–z, 0–9, or space.
    return re.sub(r"[^A-Za-z0-9 ]+", "", s)



async def search_users_function_worker(query_param: str, page_no) -> Response:
    logger.info(f"Searching users worker")

    try:
        db_conn = await get_db_conn()

        # remove any special character from the query_param
        query_param = remove_special_chars(query_param)

        page_size = 20  # Default

        # search users by first or last name or mobile number (case‐insensitive partial match)
        regex = {"$regex": query_param, "$options": "i"}

        filter_criteria = {
            "$or": [
                {"full_name": regex},
                {"dob": regex},
                {"mobile_number": regex}
            ]
        }

        # add try and except

        # 1) Total count of matching documents
        total_count = await db_conn["users"].count_documents(filter_criteria)

        # return from here is total count is 0

        # 2) Compute how many pages (ceiling division)
        total_pages = math.ceil(total_count / page_size) if total_count > 0 else 1

        resp = Response()
        resp.data["total_pages"] = total_pages
        resp.data["total_records"] = total_count
        resp.data["records_per_page"] = page_size
        resp.data["current_page"] = page_no
        

        # calculate how many documents to skip
        skip_count = (page_no - 1) * page_size
        if skip_count < 0:
            skip_count = 0

        users = await db_conn["users"].find(
                    filter_criteria,
                    {
                        # "profile_score": 0,
                        "updated_at": 0,
                        "last_profile_reminder": 0,
                        "last_message.message": 0,
                        "last_message.message_type": 0,
                        "last_message.message_category": 0,
                        "last_message.followup_question": 0,
                        "last_tip_index": 0,
                    }
                ).skip(skip_count).limit(page_size).to_list(length=None)
        
        if len(users) == 0:
            resp.message = "Users not found"
            logger.info(f"{resp.message}---{resp.error_code}")
            return resp
        
        resp.success = 1
        resp.message = "Successfully get users"
        
        # convert ObjectId(_id) --> str(id)
        # temp_users = [{"id": str(user.pop("_id", "")), **user} for user in users]
        temp_users = []
        for user in users:
            temp_user = {
                "id": str(user.pop("_id", ""))
            }

            last_message = user.pop("last_message")
            if last_message:
                last_message_timestamp = last_message.get("timestamp")
                temp_user["updated_at"] = last_message_timestamp

            
            temp_users.append(
                {
                    **temp_user, **user
                }
            )
        
        resp.data["users"] = temp_users
        logger.info(resp.message)
        return resp
            
    except Exception as e:
        logger.error(f"Error gettings user: {e}")
        return Response(message=f"Error gettings user: {e}")


async def search_users_function(query_param: str, page_no: int = 1) -> JSONResponse:

    logger.info(f"Searching users")

    try:
        search_response: Response = await search_users_function_worker(query_param, page_no)
        status_code = 200 if search_response.success else 400
        return JSONResponse(content=search_response.model_dump(), status_code=status_code)

    except Exception as e:
        logger.error(f"Error searching users")
        return JSONResponse(content=search_response.model_dump(), status_code=500)


if __name__ == "__main__":
    response = asyncio.run(search_users_function("", page_no=1))
    print(response.status_code)
    print(response.body)
