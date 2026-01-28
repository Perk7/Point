import asyncio
import os
import json
import sys

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from dotenv import load_dotenv

from ws_routes.watchers import start_watchers
from ws_routes.ws import ws_router
from chats_routes.chats import api_router
from cloud_api import CloudApi
from connections import DatabaseConnection

load_dotenv()

DB_HOST = os.getenv('DB_HOST', 'localhost')
DB_PORT = os.getenv('DB_PORT', '5432')
DB_NAME = os.getenv('DB_NAME', 'chats_db')
DB_USER = os.getenv('DB_USER', 'postgres')
DB_PASSWORD = os.getenv('DB_PASSWORD', 'password')
DATABASE_URL = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
REDIS_HOST = os.getenv('REDIS_HOST', 'localhost')
REDIS_PORT = os.getenv('REDIS_PORT', '6379')
DB_API = os.getenv('DB_HOST')

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize database connection
    db_conn = DatabaseConnection()
    try:
        await db_conn.connect(DATABASE_URL)
    except Exception as e:
        raise
    
    app.state.db = db_conn
    app.state.cloud_api = CloudApi()
    app.state.db_api = DB_API

    # Start change stream watchers
    try:
        await start_watchers(app)
    except Exception as e:
        raise

    try:
        yield
    finally:
        # Close database connection
        await db_conn.disconnect()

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
    uvicorn.run(app, host="0.0.0.0", port=os.getenv('PORT'))