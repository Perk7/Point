from psycopg2 import sql
from psycopg2.extras import DictCursor

from crud_db.db_conn import get_db_connection

async def get_user_by_email(email: str) -> tuple | None:
    conn = None
    try:
        conn = await get_db_connection()
        async with conn.cursor(cursor_factory=DictCursor) as cur:
            await cur.execute("SELECT id, username, email, avatar FROM users WHERE email = %s", (email,))
            return await cur.fetchone()
    finally:
        if conn:
            await conn.close()


async def get_users_list(emails: list[str]) -> list[dict] | None:
    if not emails:
        return None

    placeholders = ','.join(['%s'] * len(emails))
    query = f"SELECT id, username, email, avatar FROM users WHERE email IN ({placeholders})"
    conn = None
    try:
        conn = await get_db_connection()
        async with conn.cursor(cursor_factory=DictCursor) as cur:
            await cur.execute(query, tuple(emails))
            results = await cur.fetchall()
            return [{'username': r[1], 'email': r[2], 'avatar': r[3]} for r in results] if results else None
    finally:
        if conn:
            await conn.close()
        
async def get_user_by_username(username: str) -> tuple | None:
    conn = None
    try:
        conn = await get_db_connection()
        async with conn.cursor(cursor_factory=DictCursor) as cur:
            await cur.execute("SELECT id, username, email, avatar FROM users WHERE username = %s", (username,))
            return await cur.fetchone()
    finally:
        if conn:
            await conn.close()
        
        
async def add_token(email: str, token: str) -> bool:
    conn = None
    try:
        conn = await get_db_connection()
        async with conn.cursor() as cur:
            await cur.execute("UPDATE users SET tokens = array_append(tokens, %s) WHERE email = %s", (token, email))
            return cur.rowcount > 0
    except Exception:
        return False
    finally:
        if conn:
            await conn.close()

async def check_token(email: str, token: str) -> bool:
    conn = None
    try:
        conn = await get_db_connection()
        async with conn.cursor(cursor_factory=DictCursor) as cur:
            await cur.execute("SELECT tokens FROM users WHERE email = %s", (email,))
            result = await cur.fetchone()
            return token in (result['tokens'] if result else [])
    except Exception:
        return False
    finally:
        if conn:
            await conn.close()

async def swap_token(email: str, old_token: str, new_token: str) -> bool:
    conn = None
    try:
        conn = await get_db_connection()
        async with conn.cursor() as cur:
            await cur.execute("BEGIN")
            await cur.execute(
                """
                UPDATE users 
                SET tokens = array_remove(tokens, %s) 
                WHERE email = %s 
                AND %s = ANY(tokens)
                """,
                (old_token, email, old_token)
            )
            await cur.execute("""
                UPDATE users 
                SET tokens = array_append(tokens, %s) 
                WHERE email = %s
                """,
                (new_token, email)
            )
            count = cur.rowcount
            await cur.execute("COMMIT")
            return count
    except Exception:
        if conn:
            await conn.rollback()
        return False
    finally:
        if conn:
            await conn.close()

async def remove_token(email: str, token: str) -> bool:
    conn = None
    try:
        conn = await get_db_connection()
        async with conn.cursor() as cur:
            await cur.execute("UPDATE users SET tokens = array_remove(tokens, %s) WHERE email = %s", (token, email))
            return cur.rowcount > 0
    except Exception:
        return False
    finally:
        if conn:
            await conn.close()


async def create_user(email: str, username: str, avatar: str|None=None, token: str|None=None) -> bool:
    conn = None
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
        if conn:
            await conn.close()

async def update_user(email: str, update_fields: dict) -> bool:
    if not update_fields:
        return False

    valid_keys = ("username", "avatar")
    valid_fields = {key: update_fields[key] for key in valid_keys if key in update_fields}

    if not valid_fields or 'username' not in valid_fields:
        return False
    
    conn = None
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
        if conn:
            await conn.close()

async def delete_user(email: str) -> bool:
    conn = None
    try:
        conn = await get_db_connection()
        async with conn.cursor() as cur:
            await cur.execute("DELETE FROM users WHERE email = %s", (email,))
            return cur.rowcount > 0
    except:
        return False
    finally:
        if conn:
            await conn.close()
        
async def add_friend(email: str, friend_email: str, friend_nick: str) -> bool:
    conn = None
    try:
        conn = await get_db_connection()
        async with conn.cursor() as cur:
            await cur.execute(
                """
                UPDATE users 
                SET friends = array_append(friends, ROW(%s,%s)::pair) 
                WHERE email = %s
                """,
                (friend_email, friend_nick, email,)
            )
            return cur.rowcount > 0
    except Exception:
        return False
    finally:
        if conn:
            await conn.close()

async def remove_friend(email: str, friend_email: str) -> bool:
    conn = None
    try:
        conn = await get_db_connection()
        async with conn.cursor() as cur:
            await cur.execute(
                """
                UPDATE users 
                SET friends = COALESCE(
                    (
                    SELECT array_agg(friend)
                    FROM unnest(friends) AS friend
                    WHERE friend.email <> %s
                    ),
                    ARRAY[]::pair[]
                )
                WHERE email = %s;
                """,
                (friend_email, email)
            )
            return cur.rowcount > 0
    except Exception:
        return False
    finally:
        if conn:
            await conn.close()

async def get_friends(email: str) -> list[dict]:
    conn = None
    try:
        conn = await get_db_connection()
        async with conn.cursor(cursor_factory=DictCursor) as cur:
            await cur.execute(
                """
                SELECT f.email, f.username, u2.avatar
                FROM users u
                CROSS JOIN LATERAL unnest(u.friends) AS f(email, username)
                JOIN users u2 ON u2.email = f.email
                WHERE u.email = %s;
                """,
                (email, )
            )
            result = await cur.fetchall()
            return [{'email': f[0], 'username': f[1], 'avatar': f[2]} for f in result] if result else []
    except Exception:
        return []
    finally:
        if conn:
            await conn.close()

async def search_user(pattern: str) -> list[dict]:
    conn = None
    try:
        conn = await get_db_connection()
        async with conn.cursor(cursor_factory=DictCursor) as cur:
            await cur.execute(
                """
                SELECT email, username, avatar FROM users
                WHERE username ILIKE '%%' || %s || '%%' OR email = %s LIMIT 25;
                """,
                (pattern, pattern.lower())
            )
            result = await cur.fetchall()
            return [{'email': f[0], 'username': f[1], 'avatar': f[2]} for f in result] if result else []
    except Exception:
        return []
    finally:
        if conn:
            await conn.close()
        
async def get_similar_users(email: str) -> list[dict]:
    conn = None
    try:
        conn = await get_db_connection()
        async with conn.cursor(cursor_factory=DictCursor) as cur:
            await cur.execute(
                """
                WITH target_friends AS (
                    SELECT (unnest(friends)).email AS friend_email
                    FROM users
                    WHERE email = %s
                ),
                friends_of_friends AS (
                    -- Для каждого друга целевого пользователя извлекаем их избранных (email кандидатов)
                    SELECT (unnest(u.friends)).email AS candidate_email,
                        tf.friend_email AS source_friend
                    FROM users u
                    JOIN target_friends tf ON u.email = tf.friend_email
                ),
                candidates AS (
                    -- Группируем кандидатов и выбираем тех, кто встречается хотя бы у двух разных друзей
                    SELECT candidate_email
                    FROM friends_of_friends
                    GROUP BY candidate_email
                    HAVING COUNT(DISTINCT source_friend) >= 2
                )
                SELECT u.email, u.username, u.avatar
                FROM users u
                JOIN candidates c ON u.email = c.candidate_email
                WHERE u.email NOT IN (SELECT friend_email FROM target_friends)
                LIMIT 25;
                """,
                (email, )
            )
            result = await cur.fetchall()
            return [{'email': f[0], 'username': f[1], 'avatar': f[2]} for f in result] if result else []
    except Exception:
        return []
    finally:
        if conn:
            await conn.close()