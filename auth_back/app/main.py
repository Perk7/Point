import os
from datetime import datetime, timezone, timedelta
from typing import Annotated, Optional

from fastapi import FastAPI, HTTPException, status, Response, Cookie, Header, UploadFile, Query, Form
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from api.db_api import DatabaseAPI
from api.redis_api import RedisAPI
from api.mail_api import MailAPI

from auth_logic import AuthLogic
from request_types import *

load_dotenv()
app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=[os.getenv("DEVICE_HOST"), os.getenv("LOCAL_HOST"), os.getenv("BACK_MSG_HOST"), os.getenv("FRONT_HOST"), os.getenv("MONGO_API_HOST")],
    allow_credentials=True, allow_methods=["GET", "POST", "OPTIONS", "PUT"], 
    allow_headers=["Access-Control-Allow-Headers", 'Content-Type', 'Authorization', 'Access-Control-Allow-Origin']
)

auth_logic = AuthLogic()
db_api = DatabaseAPI()
redis_api = RedisAPI()
mail_api = MailAPI()

@app.post("/send-code")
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

@app.post("/check-code")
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
        
        response.set_cookie(
            key="refresh_token",
            value=refresh_token,
            httponly=True,
            max_age=30 * 24 * 60 * 60,
            
        )
        
        await db_api.add_token(email, refresh_token)
        status_resp = 'main'
    else:
        access_token = auth_logic.create_token(email, 'registration')
        status_resp = 'registration'
        
    return {
        "access_token": access_token,
        "status": status_resp
    }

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
        
    try:
        new_access_token, new_refresh_token = auth_logic.update_token(email, token)
        response.set_cookie(
                key="refresh_token",
                value=new_refresh_token,
                httponly=True,
                max_age=30 * 24 * 60 * 60
        )
        
        await db_api.swap_token(email, token, new_refresh_token)
        
        return {"access_token": new_access_token}
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token"
        )

@app.post("/verify-token")   
async def check_access_token(request: AccessTokenRequest, response: Response, refresh_token: Optional[str] = Cookie(default=None), authorization: str = Header()):
    try: 
        access_token = authorization.split(' ')[1]
        email = request.email
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Bad request"
        )
        
    user = await db_api.get_user_by_email(email)
    if not user['status']:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="You're not aouthorized"
        )
        
    decoded_token = auth_logic.check_token(email, access_token, 'access')
    if decoded_token == 'failed':   
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid access token"
        )
    if decoded_token == 'expired' and refresh_token:
        result = await renew_token(email, refresh_token, response)
        return result
    if decoded_token == 'success':
        return {"access_token": access_token}
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="You're not aouthorized"
    )

@app.put("/edit")
async def update_user(
    email: Annotated[str, Form()], clearing_avatar: Annotated[str, Form()], 
    username: Annotated[str, Form()], changing_nick: Annotated[str, Form()], response: Response, 
    refresh_token: Optional[str] = Cookie(default=None), authorization: str = Header(), 
    avatar: Optional[UploadFile] = None
):
    if not authorization:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")
    
    try:
        token = authorization.split(' ')[1]
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Bad request"
        )
    if not email or not username: 
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Bad request"
        )   
    
    decoded_token = auth_logic.check_token(email, token, 'access')
    if decoded_token == 'failed':   
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid access token"
        )
    elif decoded_token == 'expired' and refresh_token:
        result = await renew_token(email, refresh_token, response)
        access = result
    elif decoded_token == 'success':
        access = {"access_token": token}
    else:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="You're not aouthorized"
        )
    
    if changing_nick:
        user = await db_api.get_user_by_nickname(username)
        if user['status']:
            raise HTTPException(status_code=403, detail="Username already exist")
        
    success = await db_api.update_user(email, username, avatar=avatar, clearing_avatar=clearing_avatar)
    if not success:
        return {"status": False, 'token': access["access_token"]}
    
    return {"status": True, 'token': access["access_token"]}

@app.post("/registration")
async def registration(email: Annotated[str, Form()], nickname: Annotated[str, Form()], response: Response, avatar: Optional[UploadFile] = None, authorization: str = Header()):
    if not authorization:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")
    
    try:
        token = authorization.split(' ')[1]
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Bad request"
        )
    if not email or not nickname: 
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Bad request"
        )   
    
    decoded_token = auth_logic.check_token(email, token, 'registration')
    
    if decoded_token == 'failed' or decoded_token == 'expired':   
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid access token"
        )
    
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

@app.post("/verify-registration-token")   
async def check_access_token(request: AccessTokenRequest, authorization: str = Header()):
    try: 
        access_token = authorization.split(' ')[1]
        email = request.email
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Bad request"
        )
        
    decoded_token = auth_logic.check_token(email, access_token, 'registration')
    if decoded_token == 'success':
        return {"access_token": access_token}
    else:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid access token"
        )

@app.get("/logout")
async def logout(response: Response, email: str = Query(..., description="Email"), refresh_token: Optional[str] = Cookie(default=None), authorization: str = Header()):
    try: 
        access_token = authorization.split(' ')[1]
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Bad request"
        )
    if not email:
        raise HTTPException(status_code=400, msg="Email is required")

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
    
    return { "token": "" }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv('PORT')))