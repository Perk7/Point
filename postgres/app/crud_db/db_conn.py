import os

from dotenv import load_dotenv
import aiopg

load_dotenv()

async def get_db_connection():
    """Return a new aiopg connection."""
    return await aiopg.connect(
        host=os.getenv("HOST"),
        database=os.getenv("DB"),
        user=os.getenv("USER"),
        password=os.getenv("PASS"),
        port=os.getenv("PORT"),
    )