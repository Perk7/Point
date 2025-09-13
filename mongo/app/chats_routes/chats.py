from typing import Optional, Any, Dict
import json
from datetime import datetime, timezone

from fastapi import APIRouter, Request, Response, HTTPException, Cookie, Header, UploadFile, Form
from bson import ObjectId
import httpx

from serializers import transform_mongo_doc
from utils import escape_email, fetch_users_info
from connections import chat_list_connections

from chats_routes.auth_middleware import auth_middleware
from chats_routes.request_types import СreateChatRequest

api_router = APIRouter()

@api_router.post("/chats/")
async def create_chat(
                request: СreateChatRequest, 
                server_request: Request, 
                response: Response, 
                refresh_token: Optional[str] = Cookie(default=None), 
                authorization: str = Header() 
            ) -> Dict[str, Any]:
    
    ''' Create a new chat and notify members via WebSocket '''
    email = request.email
    payload = request.payload.model_dump()
    payload['unreadCounts'] = {escape_email(member): 0 for member in payload['members']}
    payload['createdAt'] = int(datetime.now(timezone.utc).timestamp())*1000
    token = await auth_middleware(email, response, refresh_token, authorization)

    try:
        id = await server_request.app.state.chats_collection.insert_one(payload)
    except Exception:
        raise HTTPException(status_code=500, detail="Server error")

    emails = payload['members']
    result = {"chat": payload}
    result["chat"]["_id"] = str(id.inserted_id)

    result['chat']['members'] = await fetch_users_info(result['chat']['members'])
    result['token'] = token

    for email_key, conns in list(chat_list_connections.items()):
        if email_key in emails:
            for ws in list(conns):
                try:
                    await ws.send_json({"type": f"chat_insert", "id": result["chat"]["_id"] , "data": result["chat"]})
                except RuntimeError:
                    continue

    return result

@api_router.put("/chats/")
async def edit_chat(
                server_request: Request, 
                response: Response, 
                email: str = Form(...), 
                chat_id: str = Form(...), 
                payload: str = Form(...), 
                avatar: Optional[UploadFile] = None,
                refresh_token: Optional[str] = Cookie(default=None), 
                authorization: str = Header() 
            ) -> Dict[str, Any]:
    
    ''' Edit an existing chat, optionally updating its avatar '''
    payload = json.loads(payload)
    token = await auth_middleware(email, response, refresh_token, authorization)
    payload.pop('_id', None)
    payload.pop('lastUpdated', None)

    try:
        if payload.get('avatar') == 'clear':
            payload['avatar'] = None
        elif avatar:
            payload['avatar'] = await server_request.app.state.cloud_api.save_chat_avatar(chat_id, avatar)

        myquery = {"_id": ObjectId(chat_id)}
        newvalues = {"$set": payload}

        id = await server_request.app.state.chats_collection.update_one(myquery, newvalues)
    except Exception:
        raise HTTPException(status_code=500, detail="Server error")

    result = {"chat": await server_request.app.state.chats_collection.find_one(id.upserted_id)}
    result['chat'] = transform_mongo_doc(result['chat'])

    result['chat']['members'] = await fetch_users_info(result['chat']['members'])
    result['token'] = token

    return result

@api_router.delete("/chats/{email}/{chat_id}")
async def delete_chat(
                email: str, 
                chat_id: str, 
                request: Request, 
                response: Response, 
                refresh_token: Optional[str] = Cookie(default=None), 
                authorization: str = Header() 
            ) -> Dict[str, Any]:
    
    ''' Delete a chat and its messages, and notify the database service '''
    token = await auth_middleware(email, response, refresh_token, authorization)
    try:
        await request.app.state.cloud_api.delete_chat_avatar(chat_id)
        res = await request.app.state.chats_collection.delete_one({"_id": ObjectId(chat_id)})
        if res.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Chat not found")

        await request.app.state.messages_collection.delete_many({"chatid": chat_id})
        async with httpx.AsyncClient() as client:
            await client.delete(f"{request.app.state.db_api}/tasks/{chat_id}")
    except httpx.RequestError:
        pass
    except Exception:
        raise HTTPException(status_code=500, detail="Server error")

    result = {"id": chat_id}
    result['token'] = token
    return result