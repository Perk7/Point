import os

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pymongo import MongoClient, ASCENDING
from dotenv import load_dotenv

from models_types import *

load_dotenv()
app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=[os.getenv("BACK_MSG_HOST")],
    allow_credentials=True, allow_methods=["GET", "POST", "OPTIONS"], 
    allow_headers=["Access-Control-Allow-Headers", 'Content-Type', 'Authorization', 'Access-Control-Allow-Origin']
)

client = MongoClient(f"mongodb://{os.getenv('MONGO_HOST')}:{os.getenv('MONGO_PORT')}")
db = client["Chatsnmessages"]
chats_collection = db["chats"]
messages_collection = db["messages"]

messages_collection.create_index([("time", ASCENDING)])

# ----- ЧАТЫ -----

@app.post("/chats/")
def create_chat(chat: Chat):
    if chats_collection.find_one({"id": chat.id}):
        raise HTTPException(status_code=400, detail="Chat already exists")
    chats_collection.insert_one(chat.dict())
    return {"message": "Chat created", "chat": chat}


@app.delete("/chats/{chat_id}")
def delete_chat(chat_id: int):
    result = chats_collection.delete_one({"id": chat_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Chat not found")
    messages_collection.delete_many({"chatid": chat_id})
    return {"message": "Chat and associated messages deleted"}

@app.get("/chats/member/{email}")
def get_chats_for_member(email: str):
    chats = list(chats_collection.find({"members": email}))
    for chat in chats:
        chat["_id"] = str(chat["_id"])
    return {"chats": chats}

# ----- СООБЩЕНИЯ -----

@app.post("/messages/")
def add_message(message: Message):
    if not chats_collection.find_one({"id": message.chatid}):
        raise HTTPException(status_code=404, detail="Chat not found")
    messages_collection.insert_one(dict(message))
    return {"message": "Message added", "message_id": message.id}


@app.delete("/messages/{message_id}")
def delete_message(message_id: int):
    result = messages_collection.delete_one({"id": message_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Message not found")
    return {"message": "Message deleted"}


@app.put("/messages/{message_id}")
def update_message(message_id: int, message: Message):
    update_result = messages_collection.update_one(
        {"id": message_id}, {"$set": message.dict()}
    )
    if update_result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Message not found")
    return {"message": "Message updated"}


@app.get("/messages/{chat_id}")
def get_messages(chat_id: int, page: int = 1, limit: int = 10):
    """
    Получение сообщений из чата с пейджинацией.
    Сообщения сортируются по времени (поле time) по возрастанию.
    """
    skip = (page - 1) * limit
    cursor = (
        messages_collection.find({"chatid": chat_id})
        .sort("time", ASCENDING)
        .skip(skip)
        .limit(limit)
    )
    messages = list(cursor)
    for msg in messages:
        msg["_id"] = str(msg["_id"])
    return {"messages": messages, "page": page, "limit": limit}


@app.get("/messages/media/{chat_id}")
def get_media_from_chat(chat_id: int):
    """
    Получить все медиа-ссылки из сообщений чата.
    Из всех сообщений, где поле media не пустое, собираются ссылки.
    """
    cursor = messages_collection.find({"chatid": chat_id, "media": {"$ne": []}})
    media_links = []
    for msg in cursor:
        media_links.extend(msg.get("media", []))
    return {"media": media_links}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv('PORT')))