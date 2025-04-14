import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from routes import chats, friends, search

load_dotenv()
app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", os.getenv("FRONT_HOST")],
    allow_credentials=True, allow_methods=["GET", "POST", "OPTIONS", "DELETE"], 
    allow_headers=["Access-Control-Allow-Headers", 'Content-Type', 'Authorization', 'Access-Control-Allow-Origin']
)

MONGO_API_URL = os.getenv('MONGO_API_HOST')
POSTGRES_API_URL = os.getenv('DB_HOST')

app.include_router(friends.router, prefix='')
app.include_router(search.router, prefix='')
app.include_router(chats.router, prefix='')

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=os.getenv('PORT'))