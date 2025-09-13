import asyncio
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import ASCENDING

from ws_routes.watchers import start_watchers
from ws_routes.ws import ws_router
from chats_routes.chats import api_router

from cloud_api import CloudApi

load_dotenv()

REPLICA_SET = "rs0"
MONGO_HOST = os.getenv('MONGO_HOST', 'localhost')
MONGO_PORT = os.getenv('MONGO_PORT', '27017')
MONGO_URI = f"mongodb://{MONGO_HOST}:{MONGO_PORT}/?replicaSet={REPLICA_SET}"
DATABASE = os.getenv('DATABASE', 'Chatsnmessages')
DB_API = os.getenv('DB_HOST')

@asynccontextmanager
async def lifespan(app: FastAPI):
    client = AsyncIOMotorClient(MONGO_URI)
    db = client[DATABASE]

    app.state.mongo_client = client
    app.state.db = db
    app.state.chats_collection = db["chats"]
    app.state.messages_collection = db["messages"]

    await app.state.messages_collection.create_index([("time", ASCENDING)])

    app.state.cloud_api = CloudApi()
    app.state.db_api = DB_API

    await start_watchers(app)

    try:
        yield
    finally:
        client = getattr(app.state, 'mongo_client', None)
        if client:
            client.close()

app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[os.getenv("DEVICE_HOST"), os.getenv("LOCAL_HOST"), os.getenv("BACK_MSG_HOST"), os.getenv("FRONT_HOST")],
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS", "PUT"],
    allow_headers=["*"]
)

app.include_router(api_router, prefix="/api")
app.include_router(ws_router, prefix='/ws')

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv('PORT', 8000)))