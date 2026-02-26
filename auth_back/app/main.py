import os
from dotenv import load_dotenv

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routes import router as api_router

load_dotenv()
app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=['localhost:3000', os.getenv("DEVICE_HOST"), os.getenv("LOCAL_HOST"), os.getenv("BACK_MSG_HOST"), os.getenv("FRONT_HOST"), os.getenv("MONGO_API_HOST")],
    allow_credentials=True, allow_methods=["GET", "POST", "OPTIONS", "PUT"], 
    allow_headers=["Access-Control-Allow-Headers", 'Content-Type', 'Authorization', 'Access-Control-Allow-Origin']
)

app.include_router(api_router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv('PORT')))