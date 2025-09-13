import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from asyncpg import create_pool
from contextlib import asynccontextmanager

from request_types import *
from routes.tasks_ws import router as tasks_router
from routes.users import router as user_router

load_dotenv()

@asynccontextmanager
async def lifespan(app: FastAPI):
    ''' Lifespan manager for FastAPI app '''
    db_pool = await create_pool(
        dsn=f"postgres://{os.getenv("USER")}:{os.getenv("PASS")}@{os.getenv("HOST")}:{os.getenv("PORT")}/{os.getenv("DB")}"
    )
    app.state.db_pool = db_pool
    #asyncio.create_task(listen_to_notifications(db_pool))
    yield
    await db_pool.close()

app = FastAPI(lifespan=lifespan)
app.include_router(tasks_router)
app.include_router(user_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[ os.getenv('BACK_AUTH_HOST'), os.getenv('BACK_MSG_HOST'), os.getenv("MONGO_API_HOST")],
    allow_credentials=True, allow_methods=["*"], allow_headers=["*"]
)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv('SERVER_PORT')))