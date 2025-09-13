import os
import asyncio
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import aioredis

from routes import router
from websocket_handlers import websocket_user_status_handler
from pubsub_listener import listen_to_redis_changes

load_dotenv()

@asynccontextmanager
async def lifespan(app: FastAPI):
    ''' Lifespan manager for FastAPI app '''
    app.state.redis = aioredis.from_url("redis://redis:6379", decode_responses=True)
    await app.state.redis.config_set("notify-keyspace-events", "AKE")
    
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
    allow_origins=[os.getenv("DEVICE_HOST"), os.getenv("LOCAL_HOST"), os.getenv("FRONT_HOST"), os.getenv('BACK_AUTH_HOST')],
    allow_credentials=True, allow_methods=["*"], allow_headers=["*"]
)

app.include_router(router)
app.websocket("/ws/user-status")(websocket_user_status_handler)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv('PORT')))