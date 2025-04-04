import asyncio
import os
from typing import List, Dict, Any

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, Query
from fastapi.middleware.cors import CORSMiddleware
import httpx
from dotenv import load_dotenv


load_dotenv()
app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", os.getenv("FRONT_HOST")],
    allow_credentials=True, allow_methods=["GET", "POST", "OPTIONS"], 
    allow_headers=["Access-Control-Allow-Headers", 'Content-Type', 'Authorization', 'Access-Control-Allow-Origin']
)

MONGO_API_URL = os.getenv('MONGO_API_HOST')
POSTGRES_API_URL = os.getenv('DB_HOST')

async def get_chats_for_user(email: str) -> List[Dict[str, Any]]:
    """
    Чаты, в которых участвует пользователь
    """
    async with httpx.AsyncClient() as client:
        resp = await client.get(f"{MONGO_API_URL}/chats/member/{email}")
    if resp.status_code != 200:
        raise HTTPException(status_code=500, detail="Ошибка получения чатов из MongoDB API")

    return resp.json()["chats"]

async def get_last_messages(chat_id: int) -> List[Dict[str, Any]]:
    params = {"page": 1, "limit": 50}
    async with httpx.AsyncClient() as client:
        resp = await client.get(f"{MONGO_API_URL}/messages/{chat_id}", params=params)
    if resp.status_code != 200:
        raise HTTPException(status_code=500, detail=f"Ошибка получения сообщений для чата {chat_id}")
    return resp.json()["messages"]

async def get_user_info(email: str) -> Dict[str, Any]:
    async with httpx.AsyncClient() as client:
        resp = await client.get(f"{POSTGRES_API_URL}/users/email/{email}")
    if resp.status_code != 200:
        raise HTTPException(status_code=500, detail=f"Ошибка получения данных пользователя {email}")
    return resp.json()

@app.get("/chats")
async def chats_list(email: str = Query(..., description="Email пользователя, для которого выбираются чаты")):
    chats = await get_chats_for_user(email)
    result = {}
    for chat in chats:
        chat_id = chat["id"]
        members = chat["members"]
        correspondent_email = members[0] if members[0] != email else members[1]
        if not correspondent_email:
            continue 
        user_info = await get_user_info(correspondent_email)
        last_messages = await get_last_messages(chat_id)
        result[chat_id] = {
            "avatar": user_info.get("avatar"),
            "name": user_info.get("username"),
            "last_messages": last_messages,
        }
    return result

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def send_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            await connection.send_text(message)

chat_list_manager = ConnectionManager()
chat_managers: Dict[int, ConnectionManager] = {}

@app.websocket("/ws/chats_list")
async def ws_chats_list(websocket: WebSocket, email: str):
    await chat_list_manager.connect(websocket)
    try:
        while True:
            await asyncio.sleep(5)
            chats = await chats_list(email)
            await websocket.send_json(chats)
    except WebSocketDisconnect:
        chat_list_manager.disconnect(websocket)

@app.websocket("/ws/chat/{chat_id}")
async def ws_chat(websocket: WebSocket, chat_id: int):
    chat_id = int(chat_id)
    if chat_id not in chat_managers:
        chat_managers[chat_id] = ConnectionManager()
    manager = chat_managers[chat_id]
    await manager.connect(websocket)
    try:
        while True:
            await asyncio.sleep(5)
            messages = await get_last_messages(chat_id)
            await websocket.send_json({"chat_id": chat_id, "messages": messages})
    except WebSocketDisconnect:
        manager.disconnect(websocket)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=os.getenv('PORT'))