import os
from typing import Annotated, Optional

from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from asyncpg import create_pool
from contextlib import asynccontextmanager

import user_crud
from cloud_api import CloudApi
from request_types import *
from tasks_ws import router as tasks_router

load_dotenv()

@asynccontextmanager
async def lifespan(app: FastAPI):
    db_pool = await create_pool(
        dsn=f"postgres://{os.getenv("USER")}:{os.getenv("PASS")}@{os.getenv("HOST")}:{os.getenv("PORT")}/{os.getenv("DB")}"
    )
    app.state.db_pool = db_pool
    #asyncio.create_task(listen_to_notifications(db_pool))
    yield
    await db_pool.close()

app = FastAPI(lifespan=lifespan)
app.include_router(tasks_router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[ os.getenv('BACK_AUTH_HOST'), os.getenv('BACK_MSG_HOST'), os.getenv("MONGO_API_HOST")],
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

@app.post("/users/email")
async def get_users_list(request: UsersListRequest):
    users = await user_crud.get_users_list(request.users)
    if not users:
        raise HTTPException(status_code=404, detail="Users not found")
    
    return {'users': users}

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

@app.put("/users/")
async def update_user(email: Annotated[str, Form()], clearing_avatar: Annotated[str, Form()], username: Annotated[str, Form()], avatar: UploadFile | None = File(None)):
    update_data = {}
    if not email or not username:
        raise HTTPException(status_code=400, detail="Email and username are require")
    
    update_data["username"] = username
    user = await user_crud.get_user_by_email(email)
    if 'avatar' in user:
        update_data["avatar"] = dict(user)['avatar']
    else: 
        update_data["avatar"] = ''
        
    if avatar and not clearing_avatar:
        saved = await cloud_api.save_avatar(email, avatar)
        if not saved:
            raise HTTPException(status_code=500, detail="Ошибка загрузки аватарки")
        avatar_url = await cloud_api.get_avatar(email)
        update_data["avatar"] = avatar_url
        
    if clearing_avatar:
        await cloud_api.delete_avatar(email)    
        update_data["avatar"] = ''
        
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

@app.put("/users/{email}/friends")
async def add_friend_by_email(email: str, friend: FriendData):
    user = await user_crud.get_user_by_email(email)
    if not user:
        raise HTTPException(404, "User not found")
    
    success = await user_crud.remove_friend(email, friend.friend_email)
    if not success:
        raise HTTPException(400, "Failed to edit friend")
    success = await user_crud.add_friend(email, friend.friend_email, friend.friend_nick)
    if not success:
        raise HTTPException(400, "Failed to add friend")
    
    return {"message": "Friend added successfully"}

@app.delete("/users/{email}/friends/{friend}")
async def remove_friend_by_email(email: str, friend: str):
    user = await user_crud.get_user_by_email(email)
    if not user:
        raise HTTPException(404, "User not found")
    
    success = await user_crud.remove_friend(email, friend)
    if not success:
        raise HTTPException(400, "Failed to remove friend")
    return {"message": "Friend removed successfully"}

@app.put("/users/{email}/friends/edit")
async def edit_friend_by_email(email: str, friend: FriendData):
    user = await user_crud.get_user_by_email(email)
    if not user:
        raise HTTPException(404, "User not found")
    
    success = await user_crud.remove_friend(email, friend.friend_email)
    if not success:
        raise HTTPException(400, "Failed to edit friend")
    success = await user_crud.add_friend(email, friend.friend_email, friend.friend_nick)
    if not success:
        raise HTTPException(400, "Failed to add friend")
    
    return {"message": "Friend edited successfully"}

@app.get("/users/{email}/friends")
async def get_friends_by_email(email: str):
    user = await user_crud.get_user_by_email(email)
    if not user:
        raise HTTPException(404, "User not found")
    
    friends = await user_crud.get_friends(email)
    
    return {"friends": friends}

@app.get("/users/search/{pattern}")
async def search_users(pattern: str):
    users = await user_crud.search_user(pattern)
    return {"users": users}

@app.get("/users/similar/{email}")
async def get_suggested_by_email(email: str):
    user = await user_crud.get_user_by_email(email)
    if not user:
        raise HTTPException(404, "User not found")
    
    users = await user_crud.get_similar_users(email)
    return {"users": users}



if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv('SERVER_PORT')))