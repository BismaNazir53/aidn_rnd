import jwt
import sys
import asyncio
from pathlib import Path
from fastapi.responses import JSONResponse
from time import time as curr_time
from datetime import datetime, timedelta, timezone

try:
    from models.response import Response
    from models.auth_user import OtpLogin
    from db import get_db_conn
    from logging_config import logger
    from config import Auth

except ImportError:
    # for single file run
    # root path of the project
    project_root = Path().resolve()
    sys.path.append(str(project_root))

    from models.response import Response
    from db import get_db_conn
    from models.auth_user import OtpLogin
    from logging_config import logger
    from config import Auth


file_error_code = "verify_otp"


async def create_access_token(data: dict, expires_delta: timedelta | None = None) -> Response:
    logger.info(f"Generating JWT token")

    try:
        if expires_delta:
            expire = datetime.now(timezone.utc) + expires_delta
        else:
            expire = datetime.now(timezone.utc) + timedelta(hours=Auth.ACCESS_TOKEN_EXPIRE_HOURS)
        data["exp"] = expire
        encoded_jwt = jwt.encode(data, Auth.SECRET_KEY, algorithm=Auth.ALGORITHM)
        logger.info(f"Generated JWT token:{encoded_jwt}")
        return Response(success=1, data={"token":encoded_jwt})
    except Exception as e:
        logger.error(f"Error while generating JWT Token: {e}")
        return Response(message=f"Error while generating JWT Token: {e}", error_code="1")


async def verify_otp_function_worker(payload: OtpLogin) -> Response:
    """
    Verify the provided OTP against Mongo, ensure not expired, then delete it.
    """
    
    logger.info(f"working on verifying the OTP")

    mobile = payload.mobile_number
    provided = payload.otp or ""
    
    try:
        db_conn = await get_db_conn()

        record = await db_conn["otps"].find_one({"mobile_number": mobile})
        if not record:
            return Response(message=f"No otp found for mobile: {mobile},", error_code="100")

        now_ms = int(curr_time() * 1000)
        expires_at_ms = record.get("expires_at", 0)
        
        # 1) Check expiration
        if expires_at_ms < now_ms:

            # Clean up expired OTP
            await db_conn["otps"].delete_one({"mobile_number": mobile})
            
            return Response(message="OTP expired")

        # 2) Check match
        if record.get("otp") != provided:
            return Response(message="Invalid OTP")

        # 3) On success, delete the OTP so it cannot be reused
        await db_conn["otps"].delete_one({"mobile_number": mobile})
        
        # Fetch user info
        user_detail = await db_conn["users"].find_one({"mobile_number": payload.mobile_number}, {"password": 0})

        # Ensure user exists and has a role
        if not user_detail:
            return Response(message="User not found", error_code="07")

        user_role = user_detail.get("role")
        if not user_role:
            return Response(message="User role not assigned", error_code="08")

        # Include role and user_id in token payload
        token_dict = {
            "mobile_number": mobile,
            "user_id": str(user_detail.get("_id")),
            "role": user_role
        }
        print("token_dict", token_dict)
        token_resp: Response = await create_access_token(data=token_dict)

        if not token_resp.success:
            return token_resp
        
        # get user information
        logger.info(f"payload.mobile_number: {payload.mobile_number}")
        user_detail = await db_conn["users"].find_one({"mobile_number": payload.mobile_number}, {"password": 0})

        response_payload = {"mobile_number": payload.mobile_number, **token_resp.data}
        if user_detail:
            user_detail["_id"] = str(user_detail["_id"])
            response_payload = {**user_detail, **token_resp.data}

        return Response(success=1, message="OTP verified successfully", data=response_payload)

    except Exception as e:
        exception_response = Response()
        exception_response.message = f"Error while verifying the OTP: {e}"
        exception_response.error_code = "06"
        logger.error(exception_response.message)
        return exception_response


async def verify_otp_function(payload: OtpLogin) -> JSONResponse:
    logger.info(f"Verifying OTP")
    try:
        verify_otp_response: Response = await verify_otp_function_worker(payload)
        if verify_otp_response.success:
            return JSONResponse(content=verify_otp_response.model_dump(), status_code=200)
        
        return JSONResponse(content=verify_otp_response.model_dump(), status_code=400)

    except Exception as e:
        verify_otp_response.message = f"Error sending message: {e}"
        verify_otp_response.error_code = "02"
        logger.error(verify_otp_response.message)
        return JSONResponse(content=verify_otp_response.model_dump(), status_code=500)


if __name__ == "__main__":
    usr = OtpLogin(mobile_number="+923044114049", otp="133962")
    response = asyncio.run(verify_otp_function(usr))
    print(response.status_code)
    print(response.body)


