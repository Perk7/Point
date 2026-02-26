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
TASKS_API_URL = (
    os.getenv('TASKS_API_URL')
    or os.getenv('DB_API_URL')
    or os.getenv('DB_API')
    or ''
).rstrip('/')
PLANKA_INTERNAL_URL = os.getenv('PLANKA_INTERNAL_URL', 'http://planka-server:1337')
PLANKA_INTERNAL_TOKEN = os.getenv('PLANKA_INTERNAL_TOKEN', '')
PLANKA_SYNC_TIMEOUT_MS = int(os.getenv('PLANKA_SYNC_TIMEOUT_MS', '10000'))
CHAT_INTERNAL_TOKEN = os.getenv('CHAT_INTERNAL_TOKEN', '')


async def ensure_schema(db_conn: DatabaseConnection) -> None:
    # Keep backwards compatibility for existing databases where initdb scripts were not re-run.
    await db_conn.execute(
        """
        CREATE TABLE IF NOT EXISTS chat_planka_links (
            chat_id UUID PRIMARY KEY REFERENCES chats(id) ON DELETE CASCADE,
            planka_project_id TEXT NOT NULL,
            planka_board_id TEXT NOT NULL,
            last_admin_email VARCHAR(255),
            synced_at BIGINT NOT NULL
        )
        """
    )
    await db_conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_chat_planka_links_project_id ON chat_planka_links(planka_project_id)"
    )
    await db_conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_chat_planka_links_board_id ON chat_planka_links(planka_board_id)"
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize database connection
    db_conn = DatabaseConnection()
    try:
        await db_conn.connect(DATABASE_URL)
        await ensure_schema(db_conn)
    except Exception as e:
        raise
    
    app.state.db = db_conn
    app.state.cloud_api = CloudApi()
    app.state.tasks_api_url = TASKS_API_URL
    app.state.planka_internal_url = PLANKA_INTERNAL_URL
    app.state.planka_internal_token = PLANKA_INTERNAL_TOKEN
    app.state.planka_sync_timeout_ms = PLANKA_SYNC_TIMEOUT_MS
    app.state.chat_internal_token = CHAT_INTERNAL_TOKEN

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
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv('PORT', '8000')))
