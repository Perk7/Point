from crud_db.db_conn import get_db_connection
 
async def delete_all_tasks_in_chat(chat_id: str) -> dict:
    """Delete all tasks by chat and return list of removed tasks and status."""
    conn = None
    try:
        conn = await get_db_connection()
        async with conn.cursor() as cur:
            await cur.execute("SELECT id, executors FROM tasks WHERE chat_id = %s", (chat_id,))
            tasks = await cur.fetchall()
            await cur.execute("DELETE FROM tasks WHERE chat_id = %s", (chat_id,))
            return {'tasks': [{'id': task[0], 'executors': task[1]} for task in tasks], 'status': True}
    except Exception:
        return {'tasks': [], 'status': False}
    finally:
        if conn:
            await conn.close()
        
async def remove_user_from_executors_chat(chat_id: str, email: str) -> dict:
    """Remove user email from executors in chat's tasks and return updated tasks."""
    conn = None
    try:
        conn = await get_db_connection()
        async with conn.cursor() as cur:
            await cur.execute(
                "UPDATE tasks SET executors = array_remove(executors, %s) WHERE chat_id = %s",
                (email, chat_id)
            )
            await cur.execute("SELECT id, executors FROM tasks WHERE chat_id = %s", (chat_id, ))
            tasks = await cur.fetchall()
            return {'tasks': [{'id': task[0], 'executors': task[1]} for task in tasks], 'status': True}
    except Exception:
        return {'tasks': [], 'status': False}
    finally:
        if conn:
            await conn.close()