import os
import asyncio
from typing import Dict, Set, Any, Optional
from bson import ObjectId
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Cookie, Response, Header, Request
from fastapi.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from contextlib import asynccontextmanager
from pymongo import ASCENDING, DESCENDING
from dotenv import load_dotenv
import httpx

from auth_middleware import auth_middleware
from request_types import *
from serializers import transform_mongo_doc

REPLICA_SET = "rs0"

MONGO_URI = f"mongodb://{os.getenv('MONGO_HOST','localhost')}:{os.getenv('MONGO_PORT','27017')}/?replicaSet={REPLICA_SET}"
DATABASE = "Chatsnmessages"
DB_API = os.getenv('DB_HOST')

@asynccontextmanager
async def startup_event(app: FastAPI):
    client = AsyncIOMotorClient(MONGO_URI)
    db = client[DATABASE]

    app.state.mongo_client = client
    app.state.db = db
    app.state.chats_collection = db["chats"]
    app.state.messages_collection = db["messages"]

    await db["messages"].create_index([("time", ASCENDING)])
    
    asyncio.create_task(watch_chats_changes(app))
    asyncio.create_task(watch_messages_changes(app))
    yield
    
    client.close()

load_dotenv()
app = FastAPI(lifespan=startup_event)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", os.getenv("MSG_BACK_HOST"), os.getenv("FRONT_HOST")],
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS", "PUT"],
    allow_headers=["*"]
)

@app.post("/api/chats/")
async def create_chat(request: СreateChatRequest, server_request: Request, response: Response, refresh_token: Optional[str] = Cookie(default=None), authorization: str = Header()) -> Dict[str, Any]:
    email = request.email
    payload = request.payload
    token = await auth_middleware(email, response, refresh_token, authorization)
    
    try:
        id = await server_request.app.state.chats_collection.insert_one(payload.model_dump())
    except:
        raise HTTPException(status_code=500, detail="Server error")
    result = {"chat": payload.model_dump()}
    result["chat"]["_id"] = str(id.inserted_id)
    
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.post(f"{DB_API}/users/email", json={'users': result['chat']['members']})
    except httpx.RequestError as exc:
        pass
    
    result['chat']['members'] = resp.json()['users']
    result['token'] = token
    
    return result

@app.delete("/api/chats/{email}/{chat_id}")
async def delete_chat(email: str, chat_id: int, request: Request, response: Response, refresh_token: Optional[str] = Cookie(default=None), authorization: str = Header()) -> Dict[str, Any]:
    token = await auth_middleware(email, response, refresh_token, authorization)
    
    res = await request.app.state.chats_collection.delete_one({"_id": ObjectId(chat_id)})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Chat not found")

    try:
        await request.app.state.messages_collection.delete_many({"chatid": chat_id})
    except:
        raise HTTPException(status_code=500, detail="Server error")
    
    result = {"id": chat_id}
    result['token'] = token
    return result

chat_list_connections: Dict[str, Set[WebSocket]] = {}
chat_conns: Dict[int, Set[WebSocket]] = {}

def detect_changed_fields(before: dict, after: dict) -> dict:
    changes = {}
    for key in after:
        if before.get(key) != after.get(key):
            changes[key] = after.get(key)
    return changes

async def watch_chats_changes(app: FastAPI):
    chats_collection = app.state.chats_collection
    async with chats_collection.watch(
        [],
        full_document="updateLookup",   
        full_document_before_change="whenAvailable"
    ) as stream:
        async for change in stream:
            op = change.get('operationType')
            if op == "delete":
                pre = change.get("fullDocumentBeforeChange")
                if pre:
                    chat_id = str(pre.get("id") or change["documentKey"]["_id"])
                    for ws in chat_conns.get(chat_id, []):
                        await ws.send_json({
                            "type": "chat_delete",
                            "id": chat_id
                        })
                continue
        
            if op == "update":
                before = change.get("fullDocumentBeforeChange")
                after = change.get("fullDocument")
                if before and after:
                    changed_fields = transform_mongo_doc(detect_changed_fields(before, after))
                
                if 'members' in changed_fields:
                    try:
                        async with httpx.AsyncClient() as client:
                            resp = await client.post(f"{DB_API}/users/email", json={'users': changed_fields['members']})
                    except httpx.RequestError as exc:
                        pass
                    changed_fields['members'] = resp.json()['users']
                
                if 'lastUpdated' in changed_fields:
                    if changed_fields['lastUpdated']:
                        message = await app.state.messages_collection.find_one({"_id": ObjectId(changed_fields['lastUpdated'])})
                        if (message):
                            changed_fields['lastUpdated'] = transform_mongo_doc(message)
                    
                full = change.get('fullDocument')
                if not full:
                    continue

                doc = transform_mongo_doc(full)
                chat_id = doc.get("_id")
                
                for email, conns in chat_list_connections.items():
                    if email in doc.get("members", []):
                        for ws in conns:
                            await ws.send_json({"type": "chat_update", "id": chat_id, "updated": changed_fields})
                
                for ws in chat_conns.get(chat_id, []):
                    await ws.send_json({"type": "chat_update", "id": chat_id, "updated": changed_fields})

async def watch_messages_changes(app: FastAPI):
    messages_collection = app.state.messages_collection
    async with messages_collection.watch(
        [],
        full_document_before_change="whenAvailable"
    ) as stream:
        async for change in stream:
            op = change.get('operationType')
            
            if op == "delete":
                pre = change.get("fullDocumentBeforeChange")
                if pre:
                    chatid = pre.get("chatid")
                    msg_id = str(pre.get("id") or change["documentKey"]["_id"])
                    for ws in chat_conns.get(chatid, []):
                        await ws.send_json({
                            "type": "message_delete",
                            "id": msg_id
                        })
                continue

            full = change.get('fullDocument')
            if not full:
                continue

            doc = transform_mongo_doc(full)
            chatid = doc.get('chatid')

            event_type = f"message_{op}"
            for ws in chat_conns.get(chatid, []):
                await ws.send_json({
                    "type": event_type,
                    "message": doc
                })

# WS: список чатов пользователя
@app.websocket("/ws/chats")
async def ws_chats(ws: WebSocket):
    chats_collection = ws.app.state.chats_collection
    await ws.accept()
    try:
        init = await ws.receive_json()
        email = init.get('email')
        if not email:
            await ws.close(code=1008)
            return
        chat_list_connections.setdefault(email, set()).add(ws)
        cursor = chats_collection.find({"members": email})
        chats = await cursor.to_list(length=None)
        chats = [transform_mongo_doc(chat) for chat in chats]
        for i in chats:
            try:
                async with httpx.AsyncClient() as client:
                    resp = await client.post(f"{DB_API}/users/email", json={'users': i['members']})
            except httpx.RequestError as exc:
                pass
            i['members'] = resp.json()['users']
            
            if (i['lastUpdated']):
                message = await app.state.messages_collection.find_one({"_id": ObjectId(i['lastUpdated'])})
                if (message):
                    i['lastUpdated'] = transform_mongo_doc(message)
            
        await ws.send_json({"type": "init", "chats": chats})

        while True:
            await ws.receive_text()

    except WebSocketDisconnect:
        chat_list_connections[email].remove(ws)

# WS: сообщения одного чата + real-time изменения
@app.websocket("/ws/chat")
async def ws_chat(ws: WebSocket):
    messages_collection = ws.app.state.messages_collection
    chats_collection = ws.app.state.chats_collection
    await ws.accept()
    try:
        init = await ws.receive_json()
        email = init.get('email')
        chat_id = init.get('chat_id')
        if not email or chat_id is None:
            await ws.close(code=1008)
            return
        # сохранить подключение
        chat_conns.setdefault(chat_id, set()).add(ws)
        # отдать последние 100 сообщений (сорт по time DESC)
        cursor = messages_collection.find({"chatid": chat_id}).sort("time", DESCENDING).limit(100)
        msgs = await cursor.to_list(length=100)
        msgs = [transform_mongo_doc(chat) for chat in msgs]
        # вернуть в хронологическом порядке
        msgs.reverse()
        await ws.send_json({"type": "init", "messages": msgs})

        # слушаем запросы клиента: добавление/обновление/удаление
        while True:
            data = await ws.receive_json()
            action = data.get('action')
            msg = data.get('message')
            if action == 'add':
                _id = await messages_collection.insert_one(msg)
                await chats_collection.update_one({"_id": ObjectId(chat_id)}, {"$set": {"lastUpdated": _id.inserted_id}})
            elif action == 'update':
                mid = msg.get('id')
                await messages_collection.update_one({"_id": ObjectId(mid)}, {"$set": msg})
            elif action == 'delete':
                mid = data.get('id')
                await messages_collection.delete_one({"_id": ObjectId(mid)})
    except WebSocketDisconnect:
        chat_conns[chat_id].remove(ws)
        
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv('PORT')))