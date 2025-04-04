import os
from typing import Annotated

from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

import user_crud
from cloud_api import CloudApi
from request_types import *

load_dotenv()
app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=[ os.getenv('BACK_AUTH_HOST'), os.getenv('BACK_MSG_HOST') ],
    allow_credentials=True, allow_methods=["*"], allow_headers=["*"]
)

cloud_api = CloudApi()

@app.get("/users/email/{email}")
async def get_user_by_email(email: str):
    user = await user_crud.get_user_by_email(email)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    result = dict(user)
    if 'token' in result:
        del result['token']
    return result

@app.get("/users/nickname/{nick}")
async def get_user_by_nickname(nick: str):
    user = await user_crud.get_user_by_username(nick)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    result = dict(user)
    if 'token' in result:
        del result['token']
    return result
    
@app.put('/tokens')
async def add_token(request: TokenRequest):
    success = await user_crud.add_token(request.email, request.token)
    if not success:
        raise HTTPException(status_code=400, detail="Failed to add token")
    return {"message": "Token added successfully"}

@app.post('/tokens/check')
async def check_token(request: TokenRequest):
    exists = await user_crud.check_token(request.email, request.token)
    return {"exists": exists}

@app.post('/tokens/add')
async def swap_token(request: SwapTokenRequest):
    success = await user_crud.swap_token(request.email, request.oldToken, request.newToken)
    if not success:
        raise HTTPException(status_code=400, detail="Failed to swap token")
    return {"message": "Token swapped successfully"}

@app.post('/tokens/remove')
async def remove_token(request: TokenRequest):
    success = await user_crud.remove_token(request.email, request.token)
    if not success:
        raise HTTPException(status_code=400, detail="Failed to remove token")
    return {"message": "Token removed successfully"}

@app.post("/users/")
async def create_user(email: Annotated[str, Form()], username: Annotated[str, Form()], token: Annotated[str, Form()], avatar: UploadFile | None = File(None)):
    if not email or not username:
        raise HTTPException(status_code=400, detail="Email and username are require")
    avatar_url = None
    if avatar: 
        avatar_url = await cloud_api.save_avatar(email, avatar)
        if not avatar_url:
            raise HTTPException(status_code=500, detail="Cloud api error")
        
    is_created = await user_crud.create_user(email, username, avatar_url, token)
    if not is_created:
        raise HTTPException(status_code=500, detail="Creating user error")
    
    return { "status": "success" }

@app.put("/users/{email}")
async def update_user(email: str, user: UserUpdate, avatar: UploadFile | None = File(None)):
    update_data = {}
    if not user.username:
        raise HTTPException(status_code=400, detail="Nickname not found")
    
    update_data["username"] = user.username
    if avatar:
        saved = await cloud_api.save_avatar(email, avatar)
        if not saved:
            raise HTTPException(status_code=500, detail="Ошибка загрузки аватарки")
        avatar_url = await cloud_api.get_avatar(email)
        update_data["avatar"] = avatar_url
    else:
        await cloud_api.delete_avatar(email)    
        
    success = await user_crud.update_user(email, update_data)
    if not success:
        raise HTTPException(status_code=404, detail="User not found")
    
    return {"message": "User updated successfully"}

@app.delete("/users/{email}")
async def delete_user(email: str):
    await cloud_api.delete_avatar(email)
    success = await user_crud.delete_user(email)
    if not success:
        raise HTTPException(status_code=404, detail="User not found")
    return {"message": "User deleted successfully"}

@app.post("/users/email/{email}/friends")
async def add_friend_by_email(email: str, friend_data: FriendData):
    user = await user_crud.get_user_by_email(email)
    if not user:
        raise HTTPException(404, "User not found")
    
    success = await user_crud.add_friend(email, friend_data.friend_email, friend_data.friend_nick)
    if not success:
        raise HTTPException(400, "Failed to add friend")
    return {"message": "Friend added successfully"}

@app.post("/users/nickname/{nick}/friends")
async def add_friend_by_nick(nick: str, friend_data: FriendData):
    user = await user_crud.get_user_by_username(nick)
    if not user:
        raise HTTPException(404, "User not found")
    
    success = await user_crud.add_friend(user['email'], friend_data.friend_email, friend_data.friend_nick)
    if not success:
        raise HTTPException(400, "Failed to add friend")
    return {"message": "Friend added successfully"}

@app.delete("/users/email/{email}/friends")
async def remove_friend_by_email(email: str, friend_data: FriendData):
    user = await user_crud.get_user_by_email(email)
    if not user:
        raise HTTPException(404, "User not found")
    
    success = await user_crud.remove_friend(email, friend_data.friend_email, friend_data.friend_nick)
    if not success:
        raise HTTPException(400, "Failed to remove friend")
    return {"message": "Friend removed successfully"}

@app.delete("/users/nickname/{nick}/friends")
async def remove_friend_by_nick(nick: str, friend_data: FriendData):
    user = await user_crud.get_user_by_username(nick)
    if not user:
        raise HTTPException(404, "User not found")
    
    success = await user_crud.remove_friend(user['email'], friend_data.friend_email, friend_data.friend_nick)
    if not success:
        raise HTTPException(400, "Failed to remove friend")
    return {"message": "Friend removed successfully"}

@app.get("/users/email/{email}/friends")
async def get_friends_by_email(email: str):
    user = await user_crud.get_user_by_email(email)
    if not user:
        raise HTTPException(404, "User not found")
    
    friends = await user_crud.get_friends(email)
    return {"friends": friends}

@app.get("/users/nickname/{nick}/friends")
async def get_friends_by_nick(nick: str):
    user = await user_crud.get_user_by_username(nick)
    if not user:
        raise HTTPException(404, "User not found")
    
    friends = await user_crud.get_friends(user['email'])
    return {"friends": friends}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv('SERVER_PORT')))