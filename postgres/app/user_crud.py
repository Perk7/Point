import os
import aiopg
from psycopg2 import sql
from psycopg2.extras import DictCursor

from dotenv import load_dotenv

load_dotenv()

async def get_db_connection():
    return await aiopg.connect(
        host=os.getenv("HOST"),
        database=os.getenv("DB"),
        user=os.getenv("USER"),
        password=os.getenv("PASS"),
        port=os.getenv("PORT"),
    )


async def get_user_by_email(email: str) -> tuple|None:
    try:
        conn = await get_db_connection()
        async with conn.cursor(cursor_factory=DictCursor) as cur:
            await cur.execute(
                "SELECT id, username, email, avatar FROM users WHERE email = %s",
                (email,),
            )
            result = await cur.fetchone()
            return result if result else None 
    finally:
        conn.close()

async def get_user_by_username(username: str) -> tuple|None:
    try:
        conn = await get_db_connection()
        async with conn.cursor(cursor_factory=DictCursor) as cur:
            await cur.execute(
                "SELECT id, username, email, avatar FROM users WHERE username = %s",
                (username,),
            )
            result = await cur.fetchone()
            return result if result else None 
    finally:
        conn.close()
        
        
async def add_token(email: str, token: str) -> bool:
    try:
        conn = await get_db_connection()
        async with conn.cursor() as cur:
            await cur.execute(
                "UPDATE users SET tokens = array_append(tokens, %s) WHERE email = %s",
                (token, email)
            )
            return cur.rowcount > 0
    except:
        return False
    finally:
        conn.close()

async def check_token(email: str, token: str) -> bool:
    try:
        conn = await get_db_connection()
        async with conn.cursor(cursor_factory=DictCursor) as cur:
            await cur.execute("SELECT tokens FROM users WHERE email = %s", (email,))
            result = await cur.fetchone()
            if result:
                tokens = result['tokens']
                return token in tokens
            return False
    except:
        return False
    finally:
        conn.close()

async def swap_token(email: str, old_token: str, new_token: str) -> bool:
    try:
        conn = await get_db_connection()
        async with conn.cursor() as cur:
            await cur.execute(
                "UPDATE users SET tokens = array_replace(tokens, %s, %s) WHERE email = %s",
                (old_token, new_token, email)
            )
            return cur.rowcount > 0
    except:
        return False
    finally:
        conn.close()

async def remove_token(email: str, token: str) -> bool:
    try:
        conn = await get_db_connection()
        async with conn.cursor() as cur:
            await cur.execute(
                "UPDATE users SET tokens = array_remove(tokens, %s) WHERE email = %s",
                (token, email)
            )
            return cur.rowcount > 0
    except:
        return False
    finally:
        conn.close()


async def create_user(email: str, username: str, avatar: str|None=None, token: str|None=None) -> bool:
    try:
        conn = await get_db_connection()
        async with conn.cursor(cursor_factory=DictCursor) as cur:
            await cur.execute(
                "INSERT INTO users (email, username, avatar, tokens) VALUES (%s, %s, %s, ARRAY[%s]) RETURNING id, email, username, avatar, tokens",
                (email, username, avatar, token)
            )
            return bool(await cur.fetchone())
    except:
        return False
    finally:
        conn.close()

async def update_user(email: str, update_fields: dict) -> bool:
    if not update_fields:
        return False

    valid_keys = ("username", "avatar")
    valid_fields = {key: update_fields[key] for key in valid_keys if key in update_fields}

    if not valid_fields or 'username' not in valid_fields:
        return False

    try:
        conn = await get_db_connection()
        set_clause = sql.SQL(", ").join(
            sql.SQL("{} = %s").format(sql.Identifier(key)) for key in valid_fields.keys()
        )
        query = sql.SQL("UPDATE users SET {fields} WHERE email = %s").format(fields=set_clause)
        values = list(valid_fields.values())
        values.append(email)
        async with conn.cursor() as cur:
            await cur.execute(query, values)
            return cur.rowcount > 0
    except: 
        return False
    finally:
        conn.close()

async def delete_user(email: str) -> bool:
    try:
        conn = await get_db_connection()
        async with conn.cursor() as cur:
            await cur.execute("DELETE FROM users WHERE email = %s", (email,))
            return cur.rowcount > 0
    except:
        return False
    finally:
        conn.close()
        
async def add_friend(email: str, friend_email: str, friend_nick: str) -> bool:
    try:
        conn = await get_db_connection()
        async with conn.cursor() as cur:
            await cur.execute(
                """
                UPDATE users 
                SET friends = array_append(friends, ROW(%s, %s)::pair) 
                WHERE email = %s
                """,
                (friend_email, friend_nick, email)
            )
            return cur.rowcount > 0
    except Exception:
        return False
    finally:
        conn.close()

async def remove_friend(email: str, friend_email: str, friend_nick: str) -> bool:
    try:
        conn = await get_db_connection()
        async with conn.cursor() as cur:
            await cur.execute(
                """
                UPDATE users 
                SET friends = array_remove(friends, ROW(%s, %s)::pair) 
                WHERE email = %s
                """,
                (friend_email, friend_nick, email)
            )
            return cur.rowcount > 0
    except Exception:
        return False
    finally:
        conn.close()

async def get_friends(email: str) -> list[dict]:
    try:
        conn = await get_db_connection()
        async with conn.cursor(cursor_factory=DictCursor) as cur:
            await cur.execute(
                "SELECT friends FROM users WHERE email = %s",
                (email,)
            )
            result = await cur.fetchone()
            if result and result['friends']:
                return [{'email': f[0], 'nick': f[1]} for f in result['friends']]
            return []
    except Exception:
        return []
    finally:
        conn.close()