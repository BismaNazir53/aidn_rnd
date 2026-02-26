from functools import wraps
from fastapi import Request, HTTPException, status
from twilio.request_validator import RequestValidator
from config import Twilio, Auth
import jwt
import re
from db import get_db_conn
from logging_config import logger
def verify_twilio_signature(func):
    """
    Description:
    Decorator to verify the incoming request, it is is valided from twilio, else raise unauthorized error
    Params: funs    
    """

    @wraps(func)
    async def wrapper(request: Request, *args, **kwargs):
        validator = RequestValidator(Twilio.TWILIO_AUTH_TOKEN)
        signature = request.headers.get("X-Twilio-Signature", "")
        
        if not signature:
            raise HTTPException(status_code=401, detail="Missing Twilio Signature")
        
        form_data = await request.form()
        post_vars = dict(form_data)
        url = str(request.url)
        
        # validate based on full url, form_data, and signature
        if not validator.validate(url, post_vars, signature):
            raise HTTPException(status_code=401, detail="Invalid Twilio Signature")
        
        return await func(request, *args, **kwargs)
    return wrapper


def verify_jwt_token(func):
    """
    Decorator to verify JWT in the Authorization header and enforce role-based access for incoming requests.
    If the token is valid and contains 'mobile_number', proceeds to call the endpoint.
    Otherwise, raises HTTPException 401.
    """

    @wraps(func)
    async def wrapper(request: Request, *args, **kwargs):
        path = request.url.path

        # 1) Detect the role from path (the part after /api/)
        match = re.match(r"^/api/([^/]+)/", path)
        if not match:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid path structure — cannot determine role",
            )

        inferred_role = match.group(1)  # e.g. "user" or "admin"

        # 2) Extract Authorization header
        auth_header = request.headers.get("Authorization")
        if not auth_header:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Missing Authorization header",
            )

        parts = auth_header.split()
        if len(parts) != 2 or parts[0].lower() != "bearer":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Malformed Authorization header",
            )

        token = parts[1]

        try:
            # 3) Decode and verify JWT token
            payload = jwt.decode(
                token,
                Auth.SECRET_KEY,
                algorithms=[Auth.ALGORITHM]
            )

            mobile_number = payload.get("mobile_number")
            if not mobile_number:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid token: missing mobile number",
                )
            db = await get_db_conn()
            # 🔥 CRITICAL: Check user still exists (or is active)
            logger.info(f"Verifying user existence for mobile number: {mobile_number}")
            user = await db.users.find_one({"mobile_number": mobile_number})
            logger.info(f"User fetched from DB for token verification: {user}")
            if not user:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="User no longer exists",
                )
            # 4) Get user role from token
            user_role = payload.get("role")
            number_of_roles = len(user_role)
            
            if not user_role:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Unauthorized: Missing role in token",
                )
            if number_of_roles>2 or number_of_roles<1:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Unauthorized: Role is not as required",
                )
            # if len(user_role)==1:
                # 5) Compare token role with inferred role
            if inferred_role not in user_role:

                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Access denied for role '{user_role}' on '{inferred_role}' route",
                )
            
            # elif number_of_roles==2:
            #     if inferred_role not in user_role:
            #         raise HTTPException(
            #             status_code=status.HTTP_403_FORBIDDEN,
            #             detail=f"Multiple roles for user: Access denied for role '{user_role}' on '{inferred_role}' route",
            #         )
    
            # 6) Attach decoded user info to request (for use inside endpoint)
            request.state.current_user = payload

        except jwt.ExpiredSignatureError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token has expired",
            )

        except jwt.InvalidTokenError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token",
            )

        # 7) Continue to endpoint if verified
        return await func(request, *args, **kwargs)

    return wrapper