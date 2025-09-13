import os
from collections import defaultdict
import asyncio
from datetime import datetime, timezone
from typing import Dict, Set, Any, Optional, Annotated
from bson import ObjectId
from fastapi import FastAPI, WebSocket, Form, UploadFile, WebSocketDisconnect, HTTPException, Cookie, Response, Header, Request
from fastapi.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from contextlib import asynccontextmanager
from pymongo import ASCENDING, DESCENDING
from dotenv import load_dotenv
import httpx
import json
from bson.errors import InvalidId

from auth_middleware import auth_middleware
from request_types import *
from serializers import transform_mongo_doc
from cloud_api import CloudApi

REPLICA_SET = "rs0"

MONGO_URI = f"mongodb://{os.getenv('MONGO_HOST','localhost')}:{os.getenv('MONGO_PORT','27017')}/?replicaSet={REPLICA_SET}"
DATABASE = "Chatsnmessages"
DB_API = os.getenv('DB_HOST')

cloud_api = CloudApi()

def escape_email(email: str) -> str:
    return email.replace('.', ':')

def unescape_email(escaped: str) -> str:
    return escaped.replace(':', '.')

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
    allow_origins=[os.getenv("DEVICE_HOST"), os.getenv("LOCAL_HOST"), os.getenv("BACK_MSG_HOST"), os.getenv("FRONT_HOST")],
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS", "PUT"],
    allow_headers=["*"]
)

@app.post("/api/chats/")
async def create_chat(request: СreateChatRequest, server_request: Request, response: Response, refresh_token: Optional[str] = Cookie(default=None), authorization: str = Header()) -> Dict[str, Any]:
    email = request.email
    payload = request.payload.model_dump()
    payload['unreadCounts'] = {escape_email(member): 0 for member in payload['members']}
    payload['createdAt'] = int(datetime.now(timezone.utc).timestamp())*1000
    token = await auth_middleware(email, response, refresh_token, authorization)
    
    try:
        id = await server_request.app.state.chats_collection.insert_one(payload)
    except:
        raise HTTPException(status_code=500, detail="Server error")
    emails = payload['members']
    result = {"chat": payload}
    result["chat"]["_id"] = str(id.inserted_id)
    
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.post(f"{DB_API}/users/email", json={'users': result['chat']['members']})
    except httpx.RequestError as exc:
        pass
    
    result['chat']['members'] = resp.json()['users']
    result['token'] = token
    
    
    for email, conns in list(chat_list_connections.items()):
        if email in emails:
            for ws in list(conns):
                try:
                    await ws.send_json({"type": f"chat_insert", "id": result["chat"]["_id"] , "data": result["chat"]})
                except RuntimeError:
                    continue
    
    
    return result

@app.put("/api/chats/")
async def edit_chat(
        server_request: Request, response: Response, 
        email: Annotated[str, Form()], chat_id: Annotated[str, Form()],
        payload: Annotated[str, Form()], avatar: Optional[UploadFile] = None, 
        refresh_token: Optional[str] = Cookie(default=None), authorization: str = Header()
    ) -> Dict[str, Any]:
    
    payload = json.loads(payload)
    token = await auth_middleware(email, response, refresh_token, authorization)
    del payload['_id']
    del payload['lastUpdated']
    
    try:
        if payload['avatar'] == 'clear':
            payload['avatar'] = None
        elif avatar:
            payload['avatar'] = await cloud_api.save_chat_avatar(chat_id, avatar)
        
        myquery = { "_id": ObjectId(chat_id) }
        newvalues = { "$set": payload }
        
        id = await server_request.app.state.chats_collection.update_one(myquery, newvalues)
    except:
        raise HTTPException(status_code=500, detail="Server error")
    
    result = {"chat": await server_request.app.state.chats_collection.find_one(id.upserted_id)}
    result['chat'] = transform_mongo_doc(result['chat'])
    
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.post(f"{DB_API}/users/email", json={'users': result["chat"]['members']})
    except httpx.RequestError as exc:
        pass
    
    result['chat']['members'] = resp.json()['users']
    result['token'] = token

    return result

@app.delete("/api/chats/{email}/{chat_id}")
async def delete_chat(email: str, chat_id: str, request: Request, response: Response, refresh_token: Optional[str] = Cookie(default=None), authorization: str = Header()) -> Dict[str, Any]:
    token = await auth_middleware(email, response, refresh_token, authorization)
    
    try:
        await cloud_api.delete_chat_avatar(chat_id)
        res = await request.app.state.chats_collection.delete_one({"_id": ObjectId(chat_id)})
        if res.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Chat not found")

        await request.app.state.messages_collection.delete_many({"chatid": chat_id})
        async with httpx.AsyncClient() as client:
            await client.delete(f"{DB_API}/tasks/{chat_id}")
    except httpx.RequestError as exc:
        pass
    except:
        raise HTTPException(status_code=500, detail="Server error")
    
    result = {"id": chat_id}
    result['token'] = token

    return result

chat_list_connections: Dict[str, Set[WebSocket]] = {}
chat_conns: Dict[str, Set[WebSocket]] = {}

def detect_changed_fields(before: dict, after: dict) -> dict:
    if not before or not after:
        return {}
    changes = {}
    for key in after:
        if before.get(key) != after.get(key):
            changes[key] = after.get(key)
    return changes

def generate_safe_decrement_pipeline(members: list, delta: int) -> list:
    set_stage = {}
    for member in members:
        escaped = escape_email(member)
        set_stage[f"unreadCounts.{escaped}"] = {
            "$max": [
                {"$subtract": [f"$unreadCounts.{escaped}", delta]},
                0
            ]
        }
    return [{"$set": set_stage}]

async def watch_chats_changes(app: FastAPI):
    chats_collection = app.state.chats_collection
    async with chats_collection.watch(
        [],
        full_document="updateLookup",   
        full_document_before_change="whenAvailable"
    ) as stream:
        try:
            async for change in stream:
                op = change.get('operationType')
                
                if op == "delete":
                    pre = change.get("fullDocumentBeforeChange")
                    if pre:
                        chat_id = str(pre.get("id") or change["documentKey"]["_id"])
                        
                        for email, conns in list(chat_list_connections.items()):
                            if email in pre.get("members", []):
                                for ws in list(conns):
                                    try:
                                        await ws.send_json({
                                            "type": "chat_delete",
                                            "id": chat_id
                                        })
                                    except RuntimeError:
                                        continue
                    continue
            
                full = change.get('fullDocument')
                if not full:
                    continue

                doc = transform_mongo_doc(full)
                chat_id = doc.get("_id")
            
                if op == "update":
                    event_type = 'update'
                    before = change.get("fullDocumentBeforeChange")
                    after = change.get("fullDocument")
                    if before and after:
                        changed_fields = transform_mongo_doc(detect_changed_fields(before, after))
                        after = transform_mongo_doc(after)
                    else:
                        continue
                    
                    if 'members' in changed_fields and before.get('members'):
                        ################# Updating tasks ##################
                        
                        after_members_set = set(changed_fields['members'])
                        removed_members = [member for member in before.get('members') if member not in after_members_set]

                        for member in removed_members:
                            if member in chat_list_connections:
                                for ws in list(chat_list_connections[member]):
                                    try:
                                        await ws.send_json({"type": "chat_kicked", "id": chat_id})  
                                    except RuntimeError:
                                        continue
                        
                        for member in removed_members:
                            try:
                                async with httpx.AsyncClient() as client:
                                    await client.delete(f"{DB_API}/tasks/{chat_id}/{member}")
                            except Exception as e:
                                print(f"Error deleting tasks for {member}: {str(e)}")
                        
                        ##################################################
                        
                        for member in before.get('members'):
                            if member not in changed_fields['members'] and member in chat_list_connections:
                                for ws in list(chat_list_connections[member]):
                                    try:
                                        await ws.send_json({"type": "chat_kicked", "id": chat_id})  
                                    except RuntimeError:
                                        continue
                        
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
                    
                    if 'members' in after:
                        try:
                            async with httpx.AsyncClient() as client:
                                resp = await client.post(f"{DB_API}/users/email", json={'users': after['members']})
                        except httpx.RequestError as exc:
                            pass
                        after['members'] = resp.json()['users']
                    
                    if 'lastUpdated' in after:
                        if after['lastUpdated']:
                            message = await app.state.messages_collection.find_one({"_id": ObjectId(after['lastUpdated'])})
                            if (message):
                                after['lastUpdated'] = transform_mongo_doc(message)
                    
                    newCounts = {}
                    if 'unreadCounts' in after and after['unreadCounts']:
                        for user in after['unreadCounts']:
                            newCounts[unescape_email(user)] = after['unreadCounts'][user]
                    after['unreadCounts'] = newCounts
                    
                    result = {'full': after, 'updated': changed_fields}
                
                if op == 'insert':
                    event_type = 'insert'  
                    result = doc
                    
                    if 'members' in result:
                        try:
                            async with httpx.AsyncClient() as client:
                                resp = await client.post(f"{DB_API}/users/email", json={'users': result['members']})
                        except httpx.RequestError as exc:
                            pass
                        result['members'] = resp.json()['users']
                    
                    if 'lastUpdated' in result:
                        if result['lastUpdated']:
                            message = await app.state.messages_collection.find_one({"_id": ObjectId(result['lastUpdated'])})
                            if (message):
                                result['lastUpdated'] = transform_mongo_doc(message)
                
                    newCounts = {}
                    if ('unreadCounts' in result and result['unreadCounts']):
                        for user in result['unreadCounts']:
                            newCounts[unescape_email(user)] = result['unreadCounts'][user]
                    result['unreadCounts'] = newCounts
                
                for email, conns in list(chat_list_connections.items()):
                    if email in doc.get("members", []):
                        for ws in list(conns):
                            try:
                                await ws.send_json({"type": f"chat_{event_type}", "id": chat_id, "data": result})
                            except RuntimeError:
                               continue
                                    
                for ws in list(chat_conns.get(chat_id, [])):
                    try:
                        await ws.send_json({"type": f"chat_{event_type}", "id": chat_id, "data": result})
                    except RuntimeError:
                        continue
                    
        except (WebSocketDisconnect, InvalidId) as e:
            print(e)

async def watch_messages_changes(app: FastAPI):
    messages_collection = app.state.messages_collection
    
    buffer = {}
    FLUSH_INTERVAL = 0.05 
    flush_task = None
    
    async def flush_buffers():
        for chatid, data in list(buffer.items()):
            if chatid in chat_conns:
                for ws in list(chat_conns[chatid]):
                    for email, message_ids in list(data.items()):
                        try:
                            await ws.send_json({
                                "type": 'messages_read',
                                'email': email,
                                "messages": message_ids
                            })
                        except (WebSocketDisconnect, RuntimeError):
                            pass
        buffer.clear()
    
    async with messages_collection.watch(
        [],
        full_document="updateLookup",   
        full_document_before_change="whenAvailable"
    ) as stream:
        try:
            async for change in stream:
                op = change.get('operationType')
                pre = change.get("fullDocumentBeforeChange")
                full = change.get('fullDocument')
                
                if op == "delete":
                    if pre:
                        chatid = pre.get("chatid")
                        msg_id = str(pre.get("id") or change["documentKey"]["_id"])
                        for ws in list(chat_conns.get(chatid, [])):
                            try:
                                await ws.send_json({
                                    "type": "message_delete",
                                    "id": msg_id
                                })
                            except RuntimeError:
                                continue
                    continue

                if not full:
                    continue

                doc = transform_mongo_doc(full)
                chatid = doc.get('chatid')
                event_type = f"message_{op}"
                
                if op == "update":
                    changes = detect_changed_fields(pre, full)
                    if 'read' in changes:
                        if chatid not in buffer:
                            buffer[chatid] = defaultdict(list)
                        for user in doc.get('read', []):
                            buffer[chatid][user].append(str(doc['_id']))
                    
                        if flush_task:
                            flush_task.cancel()
                        flush_task = asyncio.create_task(asyncio.sleep(FLUSH_INTERVAL))
                        flush_task.add_done_callback(lambda _: asyncio.create_task(flush_buffers()))
                    
                        continue
                    
                for ws in chat_conns.get(chatid, []):
                    try:
                        await ws.send_json({
                            "type": event_type,
                            "message": doc
                        })
                    except RuntimeError:
                        continue

        except (WebSocketDisconnect, asyncio.CancelledError) as e:
            await flush_buffers()
            print(f"Connection closed: {e}")
        finally:
            await flush_buffers()

@app.websocket("/ws/chats")
async def ws_chats(ws: WebSocket):
    chats_collection = ws.app.state.chats_collection
    await ws.accept()
    try:
        email = ''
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
            async with httpx.AsyncClient() as client:
                resp = await client.post(f"{DB_API}/users/email", json={'users': i['members']})
                i['members'] = resp.json()['users']
            
                if ('lastUpdated' in i and i['lastUpdated']):
                    message = await app.state.messages_collection.find_one({"_id": ObjectId(i['lastUpdated'])})
                    if (message):
                        i['lastUpdated'] = transform_mongo_doc(message)
                
                newCounts = {}
                if ('unreadCounts' in i and i['unreadCounts']):
                    for user in i['unreadCounts']:
                        newCounts[unescape_email(user)] = i['unreadCounts'][user]
                i['unreadCounts'] = newCounts
            
        await ws.send_json({"type": "init", "chats": chats})

        while True:
            await ws.receive_text()
            
    except httpx.RequestError as exc:
        pass
    except InvalidId as e:
        print(e)
    except WebSocketDisconnect:
        if email:
            chat_list_connections[email].remove(ws)

MESSAGE_PAGE_LIMIT = 100
        
@app.websocket("/ws/chat")
async def ws_chat(ws: WebSocket):
    messages_collection = ws.app.state.messages_collection
    chats_collection = ws.app.state.chats_collection
    await ws.accept()
    try:
        chat_id = ''
        init = await ws.receive_json()
        email = init.get('email')
        chat_id = init.get('chat_id')
        if not email or chat_id is None:
            await ws.close(code=1008)
            return
        
        chat_conns.setdefault(chat_id, set()).add(ws)
        
        cursor = messages_collection.find({"chatid": chat_id}).sort("time", DESCENDING).limit(MESSAGE_PAGE_LIMIT)
        msgs = await cursor.to_list(length=MESSAGE_PAGE_LIMIT)
        msgs = [transform_mongo_doc(chat) for chat in msgs]
        
        msgs.reverse()
        await ws.send_json({"type": "init", "messages": msgs})

        while True:
            data = await ws.receive_json()
            action = data.get('action')
            if action == 'load_previous':
                oldest_time = data.get('oldest_time')
                if not oldest_time:
                    await ws.send_json({"type": "error", "message": "Missing oldest_time"})
                    continue
                
                cursor = messages_collection.find({
                    "chatid": chat_id,
                    "time": {"$lt": oldest_time}
                }).sort("time", DESCENDING).limit(MESSAGE_PAGE_LIMIT)
                previous_msgs = await cursor.to_list(length=MESSAGE_PAGE_LIMIT)
                previous_msgs.reverse() 
                transformed_previous = [transform_mongo_doc(msg) for msg in previous_msgs]
                
                await ws.send_json({
                    "type": "previous_messages",
                    "messages": transformed_previous
                })
            elif action == 'add':
                msg = data.get('message')
                _id = await messages_collection.insert_one(msg)
                
                chat = await chats_collection.find_one({"_id": ObjectId(chat_id)})
                members = chat.get('members', [])
                sender = msg.get('sender')
                inc_updates = {f"unreadCounts.{escape_email(member)}": 1 for member in members if member != sender}
                
                await chats_collection.update_one({"_id": ObjectId(chat_id)}, {"$set": {"lastUpdated": _id.inserted_id}, "$inc": inc_updates})
            elif action == 'update':
                msg = data.get('message')
                mid = msg.get('id')
                await messages_collection.update_one({"_id": ObjectId(mid)}, {"$set": msg})
            elif action == 'delete':
                mid = data.get('id')
                object_mid = ObjectId(mid)
                
                message = await messages_collection.find_one({"_id": object_mid})
                if not message:
                    continue
                
                chat_id = message['chatid']
                chat = await chats_collection.find_one({"_id": ObjectId(chat_id)})
                if not chat:
                    continue
                
                sender = message.get('sender', '')
                members = chat.get('members', [])
                read_users = set(message.get('read', []))
                unread_members = [m for m in members if m not in read_users and m != sender]
                
                if unread_members:
                    pipeline = generate_safe_decrement_pipeline(unread_members, 1)
                    await chats_collection.update_one(
                        {"_id": ObjectId(chat_id)},
                        pipeline
                    )
                    
                delete_result = await messages_collection.delete_one({"_id": object_mid})
                if delete_result.deleted_count > 0:
                    
                    chat = await chats_collection.find_one({"_id": ObjectId(chat_id)})
                    if chat and chat.get('lastUpdated') == object_mid:
                        previous_message = await messages_collection.find_one(
                            {"chatid": chat_id, "_id": {"$ne": object_mid}},
                            sort=[("time", DESCENDING)]
                        )
                        new_last_updated = previous_message["_id"] if previous_message else None

                        await chats_collection.update_one(
                            {"_id": ObjectId(chat_id)},
                            {"$set": {"lastUpdated": new_last_updated}}
                        )
            elif action == 'read':
                message_ids = data.get('messages', [])
                if not isinstance(message_ids, list):
                    await ws.send_json({"type": "error", "message": "messageIds must be a list"})
                    continue
                
                message_oids = [ObjectId(mid) for mid in message_ids]
                result = await messages_collection.update_many(
                    {"_id": {"$in": message_oids}, "read": {"$nin": [email]}},
                    {"$addToSet": {"read": email}}
                )
                count = result.modified_count
                if count > 0:
                    pipeline = generate_safe_decrement_pipeline([email], count)
                    await chats_collection.update_one(
                        {"_id": ObjectId(chat_id)},
                        pipeline
                    )
    
    except InvalidId as e:
        print(e)
    except (WebSocketDisconnect) as e:
        if chat_id and email:
            if ws in chat_conns.get(chat_id, set()):
                chat_conns[chat_id].remove(ws)
                
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv('PORT')))