from datetime import datetime, timezone, timedelta
from typing import Annotated, Optional

from fastapi import APIRouter, HTTPException, status, Response, Cookie, Header, UploadFile, Query, Form, Request
from dotenv import load_dotenv

from request_types import *
from api.db_api import DatabaseAPI
from api.redis_api import RedisAPI
from api.mail_api import MailAPI

from auth_logic import AuthLogic

load_dotenv()
router = APIRouter()

auth_logic = AuthLogic()
db_api = DatabaseAPI()
redis_api = RedisAPI()
mail_api = MailAPI()

def _extract_token(authorization: str) -> str:
    try:
        return authorization.split(' ')[1]
    except Exception:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Bad request")

async def renew_token(email: str, token: str, response: Response):
    if not token or not email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token or email is missing"
        )
    is_token_saved = await db_api.check_token(email, token)
    if not is_token_saved['exists']:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="You're not authorized"
        )
        
    result = auth_logic.update_token(email, token)
    if not result:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired refresh token")

    new_access_token, new_refresh_token = result
    response.set_cookie(key="refresh_token", value=new_refresh_token, httponly=True, max_age=30 * 24 * 60 * 60)
    await db_api.swap_token(email, token, new_refresh_token)
    return {"access_token": new_access_token}

@router.post("/send-code")
async def request_code(email_request: EmailRequest):
    email = email_request.email

    if not auth_logic.validate_email(email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Incorrect email format, the format should be mailname@example.com./ru"
        )
    saved_code = await redis_api.get_code(email)
    if saved_code['status'] and saved_code['value']['expired'] > int(datetime.now(timezone.utc).timestamp())*1000:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Internal server error"
        )
    
    code = auth_logic.generate_code()
    codeResend = int((datetime.now(timezone.utc) + timedelta(minutes=1)).timestamp())*1000
    await mail_api.send_mail_code(email, code)
    await redis_api.delete_attempts(email)
    await redis_api.set_code(email, code, codeResend)

    return {"codeResend": codeResend, "email": email}


@router.post("/check-code")
async def check_code(code_request: CodeRequest, response: Response):
    email = code_request.email
    code = code_request.code

    attempts = await redis_api.get_attempts(email)

    if attempts['status'] and 'value' in attempts and int(attempts['value']) >= 5:
        ttl = await redis_api.ttl_attempts(email)
        if 'value' in ttl and ttl['value'] > 0:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Too many attempts. Try again later"
            )
        else:
            await redis_api.delete_attempts(email)

    saved_code = await redis_api.get_code(email)
    if not saved_code['status'] or (saved_code['status'] and saved_code['value']['code'] != code):
        new_attempts = await redis_api.incr_attempts(email)

        if new_attempts['status'] and new_attempts['value'] >= 5:
            await redis_api.expire_attempts(email, 300) 
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many attempts. Try again later"
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid code"
            )
    
    await redis_api.delete_attempts(email)
    await redis_api.delete_code(email)
    user = await db_api.get_user_by_email(email)
        
    if user['status']:
        access_token = auth_logic.create_token(email, 'access')
        refresh_token = auth_logic.create_token(email, 'refresh')

        response.set_cookie(key="refresh_token", value=refresh_token, httponly=True, max_age=30 * 24 * 60 * 60)

        await db_api.add_token(email, refresh_token)
        status_resp = 'main'
    else:
        access_token = auth_logic.create_token(email, 'registration')
        status_resp = 'registration'

    return {"access_token": access_token, "status": status_resp}

@router.post("/verify-token")   
async def check_access_token(request: AccessTokenRequest, response: Response, refresh_token: Optional[str] = Cookie(default=None), authorization: str = Header()):
    access_token = _extract_token(authorization)
    email = request.email

    user = await db_api.get_user_by_email(email)
    if not user['status']:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="You're not aouthorized")

    result = auth_logic.check_token(email, access_token, 'access')
    if result == 'expired' and refresh_token:
        return await renew_token(email, refresh_token, response)
    if result == 'success':
        return {"access_token": access_token}
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="You're not aouthorized"
    )


@router.post("/planka/verify")
async def planka_verify(request_obj: Request):
    """Endpoint used by Planka SSO bridge.

    Expects JSON: { "token": "<access_token>" }
    Returns: { status: True, user: { email, username } } on success
    """
    # Get JSON body from request
    try:
        body = await request_obj.json()
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid JSON body")
    
    token = body.get('token') if isinstance(body, dict) else None
    
    if not token:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing token")

    # Try to decode token using access secret
    try:
        # reuse AuthLogic internals
        from auth_logic import AuthLogic
        import jwt

        # instantiate to get secrets/algorithm
        logic = AuthLogic()
        secret = logic._secrets.get('access')
        
        if not secret:
            raise Exception('Missing secret')

        payload = jwt.decode(token, secret, algorithms=[logic.algorithm])
        email = payload.get('sub')
        ttype = payload.get('type')

        if not email or ttype != 'access':
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

        # Optionally verify user exists
        user = await db_api.get_user_by_email(email)
        if not user['status']:
            # If user not present, still return success with minimal user info
            return {"status": True, "user": {"email": email, "username": email.split('@')[0]}}

        # return user info
        return {"status": True, "user": {"email": email, "username": user.get('nickname') or email.split('@')[0]}}
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired")
    except HTTPException:
        raise
    except Exception as e:
        print(f"[PLANKA VERIFY ERROR] {str(e)}", flush=True)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")


@router.put("/edit")
async def update_user(
    email: Annotated[str, Form()], clearing_avatar: Annotated[str, Form()], 
    username: Annotated[str, Form()], changing_nick: Annotated[str, Form()], response: Response, 
    refresh_token: Optional[str] = Cookie(default=None), authorization: str = Header(), 
    avatar: Optional[UploadFile] = None
):
    if not authorization:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")

    token = _extract_token(authorization)
    if not email or not username: 
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Bad request"
        )   
    
    # validate or renew access token
    if auth_logic.check_token(email, token, 'access') == 'expired' and refresh_token:
        access = await renew_token(email, refresh_token, response)
    else:
        access = {"access_token": token} if auth_logic.check_token(email, token, 'access') == 'success' else None
        if not access:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="You're not aouthorized")
    
    if changing_nick:
        user = await db_api.get_user_by_nickname(username)
        if user['status']:
            raise HTTPException(status_code=403, detail="Username already exist")
        
    success = await db_api.update_user(email, username, avatar=avatar, clearing_avatar=clearing_avatar)
    if not success:
        return {"status": False, 'token': access["access_token"]}
    
    return {"status": True, 'token': access["access_token"]}


@router.post("/registration")
async def registration(email: Annotated[str, Form()], nickname: Annotated[str, Form()], response: Response, avatar: Optional[UploadFile] = None, authorization: str = Header()):
    if not authorization:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")

    token = _extract_token(authorization)
    if not email or not nickname:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Bad request")

    decoded_token = auth_logic.check_token(email, token, 'registration')
    if decoded_token != 'success':
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid access token")
    
    user_exist = await db_api.get_user_by_nickname(nickname)
    if user_exist['status']:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="User already exist")
    
    await db_api.create_user(email, nickname, token, avatar=avatar)
    redis_api.delete_code(email)
    access_token = auth_logic.create_token(email, 'access')
    refresh_token = auth_logic.create_token(email, 'refresh')
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        max_age=30 * 24 * 60 * 60,
        
    )
    await db_api.add_token(email, refresh_token)

    return {
        "access_token": access_token
    }


@router.post("/verify-registration-token")   
async def check_access_token_registration(request: AccessTokenRequest, authorization: str = Header()):
    access_token = _extract_token(authorization)
    email = request.email

    decoded_token = auth_logic.check_token(email, access_token, 'registration')
    if decoded_token == 'success':
        return {"access_token": access_token}
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid access token")


@router.get("/logout")
async def logout(response: Response, email: str = Query(..., description="Email"), refresh_token: Optional[str] = Cookie(default=None), authorization: str = Header()):
    access_token = _extract_token(authorization)
    if not email:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email is required")

    decoded_token = auth_logic.check_token(email, access_token, 'access')
    if decoded_token != 'success':
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="You're not authorized"
        )
        
    if refresh_token:
        token_in_db = await db_api.check_token(email, refresh_token)
        if token_in_db:
            await db_api.remove_token(email, refresh_token)
        response.delete_cookie(key="refresh_token")

    return {"token": ""}
