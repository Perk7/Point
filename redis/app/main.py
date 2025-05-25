import os
import json
import asyncio
from contextlib import asynccontextmanager
from typing import Dict, List, Set

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query, WebSocket, WebSocketDisconnect, status
from fastapi.middleware.cors import CORSMiddleware
import aioredis
from pydantic import BaseModel

load_dotenv()

class TrackedConnection:
    def __init__(self, websocket: WebSocket):
        self.websocket = websocket
        self.subscribed_emails: Set[str] = set()

@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.redis = aioredis.from_url("redis://redis:6379", decode_responses=True)
    app.state.active_connections = []
    
    task = asyncio.create_task(listen_to_redis_changes(app))
    
    yield
    
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass
    
    await app.state.redis.close()
    print("Redis connection closed")

app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://192.168.0.14:5173", os.getenv("FRONT_HOST"), os.getenv('BACK_AUTH_HOST')],
    allow_credentials=True, allow_methods=["*"], allow_headers=["*"]
)

redis_client = aioredis.from_url("redis://redis:6379", decode_responses=True)

active_connections: List[WebSocket] = []

class CodeData(BaseModel):
    email: str
    data: Dict[str, str | int]

class UserStatus(BaseModel):
    lastVisited: int
    online: bool
    reading: str

@app.websocket("/ws/user-status")
async def websocket_user_status(websocket: WebSocket):
    await websocket.accept()
    redis = websocket.app.state.redis
    
    try:
        initial_data = await websocket.receive_text()
        subscription_data = json.loads(initial_data)
        emails = set(subscription_data.get('subscribe', []))
    except (json.JSONDecodeError, KeyError):
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    connection = TrackedConnection(websocket)
    connection.subscribed_emails = emails
    app.state.active_connections.append(connection)

    for email in emails:
        key = f"user_status:{email}"
        value = await redis.get(key)
        if value:
            try:
                status_data = json.loads(value)
                await websocket.send_json({
                    "email": email,
                    "data": status_data
                })
            except json.JSONDecodeError:
                pass  

    try:
        while True:
            message = await websocket.receive_text()
            try:
                data = json.loads(message)
                if 'add' in data and isinstance(data['add'], str):
                    new_email = data['add'].lower()
                    connection.subscribed_emails.add(new_email)
                    
                    key = f"user_status:{new_email}"
                    value = await redis.get(key)
                    if value:
                        try:
                            status_data = json.loads(value)
                            await websocket.send_json({
                                "email": new_email,
                                "data": status_data
                            })
                        except json.JSONDecodeError:
                            pass
                        
            except json.JSONDecodeError:
                pass

    except WebSocketDisconnect:
        websocket.app.state.active_connections.remove(connection)

@app.post("/update-user-status")
async def update_user_status(email: str, status: UserStatus):
    key = f"user_status:{email}"
    value = json.dumps(status.model_dump())
    await redis_client.set(key, value)
    return {"message": "Status updated", "email": email}

async def listen_to_redis_changes(app: FastAPI):
    redis = app.state.redis
    pubsub = redis.pubsub()
    await pubsub.psubscribe("__keyspace@0__:user_status:*")
    
    try:
        while True:
            message = await pubsub.get_message(ignore_subscribe_messages=True)
            if message:
                channel = message['channel']
                event = message['data']
                redis_key = channel.split(':', 1)[1]
                
                if redis_key.startswith('user_status:'):
                    email = redis_key.split(':', 1)[1]
                    value = await redis.get(redis_key)
                    data = json.loads(value) if value else None
                    
                    # Рассылаем обновления только подписаным клиентам
                    for connection in app.state.active_connections.copy():
                        if email in connection.subscribed_emails:
                            try:
                                await connection.websocket.send_json({
                                    "email": email,
                                    "data": data
                                })
                            except Exception as e:
                                app.state.active_connections.remove(connection)
                                print(f"Connection error: {e}")
            
            await asyncio.sleep(0.01)
    except asyncio.CancelledError:
        await pubsub.unsubscribe()
        await pubsub.close()
        print("Redis pubsub connection closed")

@app.get("/get-code")
async def get_code(email: str = Query(..., description="Email")):
    if not email:
        raise HTTPException(status_code=400, detail="Email required")
    
    key = f"code_{email}"
    value = await redis_client.get(key)
    if not value:
        raise HTTPException(status_code=404, detail="Code not found")
    
    try:
        data = json.loads(value)
    except json.JSONDecodeError:
        raise HTTPException(status_code=500, detail="Invalid data format")
    
    return {"email": email, "value": data}

@app.post("/set-code")
async def set_code(data: CodeData):
    key = f"code_{data.email}"
    await redis_client.set(key, json.dumps(data.data))
    return {"message": "Code set", "email": data.email}

@app.delete("/delete-code")
async def delete_code(email: str = Query(..., description="Email")):
    key = f"code_{email}"
    deleted = await redis_client.delete(key)
    if not deleted:
        raise HTTPException(status_code=404, detail="Code not found")
    return {"message": "Code deleted", "email": email}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv('PORT')))