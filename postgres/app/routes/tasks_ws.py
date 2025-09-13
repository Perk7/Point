import json
import asyncio
from collections import defaultdict
from datetime import datetime
from typing import Iterable, List, Tuple, Any, Dict

from fastapi import WebSocket, WebSocketDisconnect, HTTPException
from fastapi.routing import APIRouter
from asyncpg import Pool

from crud_db.user_crud import get_users_list
from crud_db.task_crud import delete_all_tasks_in_chat, remove_user_from_executors_chat

async def get_tasks_with_users(tasks: Iterable) -> list:
    """Attach user records to task executors and convert datetimes to ms timestamps."""
    all_emails = set()
    for task in tasks:
        executors = task.get('executors', []) if isinstance(task, dict) else task['executors']
        all_emails.update(executors or [])

    user_records = await get_users_list(list(all_emails)) if all_emails else []
    users = [dict(u) for u in user_records] if user_records else []
    user_map = {u['email']: u for u in users}

    result = []
    for task in tasks:
        task_dict = dict(task)
        exec_emails = task_dict.get('executors') or []
        task_dict['executors'] = [user_map[e] for e in exec_emails if e in user_map]

        for k, v in list(task_dict.items()):
            if isinstance(v, datetime):
                task_dict[k] = int(v.timestamp() * 1000)

        result.append(task_dict)

    return result

class ConnectionManager:
    '''Manages WebSocket connections for chats and users.'''
    def __init__(self):
        self.active_chat_connections: Dict[str, List[WebSocket]] = defaultdict(list)
        self.active_user_connections: Dict[str, List[WebSocket]] = defaultdict(list)
        self.chat_lock = asyncio.Lock()
        self.user_lock = asyncio.Lock()

    async def _connect(self, websocket: WebSocket, key: str, connections_map: Dict[str, List[WebSocket]], lock: asyncio.Lock):
        '''Connect a WebSocket to a specific chat or user'''
        await websocket.accept()
        async with lock:
            connections_map[key].append(websocket)

    async def _disconnect(self, websocket: WebSocket, key: str, connections_map: Dict[str, List[WebSocket]], lock: asyncio.Lock):
        '''Disconnect a WebSocket from a specific chat or user'''
        async with lock:
            if websocket in connections_map.get(key, []):
                connections_map[key].remove(websocket)

    # --- Connection Management ---
    async def connect_chat(self, websocket: WebSocket, chat_id: str):
        await self._connect(websocket, chat_id, self.active_chat_connections, self.chat_lock)

    async def connect_user(self, websocket: WebSocket, user_email: str):
        await self._connect(websocket, user_email, self.active_user_connections, self.user_lock)

    # --- Disconnection Management ---
    async def disconnect_chat(self, websocket: WebSocket, chat_id: str):
        await self._disconnect(websocket, chat_id, self.active_chat_connections, self.chat_lock)

    async def disconnect_user(self, websocket: WebSocket, user_email: str):
        await self._disconnect(websocket, user_email, self.active_user_connections, self.user_lock)

    # --- Initial Tasks ---
    async def send_initial_chat_tasks(self, websocket: WebSocket, chat_id: str, pool: Pool):
        async with pool.acquire() as conn:
            tasks = await conn.fetch("SELECT * FROM tasks WHERE chat_id = $1", chat_id)
            await websocket.send_json({'operation': 'INITIAL', 'data': await get_tasks_with_users(tasks)})

    async def send_initial_user_tasks(self, websocket: WebSocket, user_email: str, pool: Pool):
        async with pool.acquire() as conn:
            tasks = await conn.fetch("SELECT * FROM tasks WHERE $1 = ANY(executors)", user_email)
            await websocket.send_json({'operation': 'INITIAL', 'data': await get_tasks_with_users(tasks)})

    async def _broadcast(self, connections_map: Dict[str, List[WebSocket]], lock: asyncio.Lock, key: str, message: str):
        '''Broadcast a message to all WebSocket connections for a specific chat or user'''
        async with lock:
            for connection in list(connections_map.get(key, [])):
                try:
                    await connection.send_text(message)
                except WebSocketDisconnect:
                    pass

    # --- Broadcasting ---
    async def broadcast_to_chat(self, chat_id: str, message: str):
        await self._broadcast(self.active_chat_connections, self.chat_lock, chat_id, message)

    async def broadcast_to_user(self, user_email: str, message: str):
        await self._broadcast(self.active_user_connections, self.user_lock, user_email, message)

manager = ConnectionManager()
router = APIRouter()

@router.delete("/tasks/{chat_id}")
async def delete_all_chat_tasks(chat_id: str):
    result = await delete_all_tasks_in_chat(chat_id)
    if not result['status']:
        raise HTTPException(400, "Failed to delete tasks")

    payload_template = lambda tid: json.dumps({'operation': 'DELETE', 'data': {'id': tid}})
    for task in result['tasks']:
        payload = payload_template(task['id'])
        await manager.broadcast_to_chat(chat_id, payload)
        for email in task.get('executors', []):
            await manager.broadcast_to_user(email, payload)

    return {"status": result['status']}

@router.delete("/tasks/{chat_id}/{email}")
async def remove_user_from_chat_tasks(chat_id: str, email: str):
    result = await remove_user_from_executors_chat(chat_id, email)
    if not result['status']:
        raise HTTPException(400, "Failed to delete user from tasks")

    for task in result['tasks']:
        if not task:
            continue
        updated = (await get_tasks_with_users([dict(task)]))[0]
        await manager.broadcast_to_chat(chat_id, json.dumps({'operation': 'UPDATE', 'data': updated}))
        await manager.broadcast_to_user(email, json.dumps({'operation': 'DELETE', 'data': {'id': task['id']}}))

    return {"status": result['status']}

class QueryBuilder:
    '''Builds SQL queries for task operations.'''
    
    OPTIONAL_FIELDS = [
        ('descr', 'descr', lambda x: x),
        ('executors', 'executors', lambda x: x),
        ('deadline', 'deadline', lambda x: datetime.fromtimestamp(int(x) / 1000) if x else None),
        ('progress', 'progress', lambda x: x),
    ]

    @classmethod
    def _build_insert(cls, task_data: dict) -> Tuple[str, List[Any]]:
        '''Builds an SQL INSERT query for a task.'''
        columns = ['name', 'status', 'chat_id']
        values: List[Any] = [task_data['name'], task_data['status'], task_data['chat_id']]

        for data_field, db_column, converter in cls.OPTIONAL_FIELDS:
            if data_field in task_data:
                columns.append(db_column)
                values.append(converter(task_data[data_field]))

        columns_str = ', '.join(columns)
        placeholders = ', '.join([f'${i+1}' for i in range(len(values))])
        query = f"INSERT INTO tasks ({columns_str}) VALUES ({placeholders}) RETURNING *"
        return query, values

    @classmethod
    def _build_update(cls, task_id: Any, task_fields: dict) -> Tuple[str, List[Any]]:
        '''Builds an SQL UPDATE query for a task.'''
        updates = []
        params: List[Any] = []
        valid_fields = ['name', 'descr', 'executors', 'deadline', 'status', 'progress']

        for field in valid_fields:
            if field in task_fields:
                updates.append(f"{field} = ${len(params) + 1}")
                value = task_fields[field]
                if field == 'deadline' and value:
                    params.append(datetime.fromtimestamp(int(value) / 1000))
                else:
                    params.append(value)

        if not updates:
            return '', []

        params.append(task_id)
        query = f"UPDATE tasks SET {', '.join(updates)} WHERE id = ${len(params)}"
        return query, params

class TaskWebSocketHandler:
    '''Handles WebSocket connections for task updates.'''
    
    VALID_STATUSES = {'ToDo', 'In progress', 'Done', 'Backlog'}
    
    @classmethod
    async def _listen_to_notifications(cls, data, event, old_executors=None):
        '''Listens for task update notifications.'''
        
        # Notify users removed from executors list about deletion
        if event == 'UPDATE' and old_executors is not None:
            old_emails = set(old_executors)
            new_emails = set(data.get('executors', []))
            for email in (old_emails - new_emails):
                await manager.broadcast_to_user(email, json.dumps({'operation': 'DELETE', 'data': {'id': data['id']}}))

        tasks_data = await get_tasks_with_users([data])
        tasks_data = tasks_data[0]
        payload = json.dumps({'operation': event, 'data': tasks_data})

        chat_id = tasks_data.get('chat_id')
        if chat_id is not None:
            await manager.broadcast_to_chat(chat_id, payload)

        for email in data.get('executors', []):
            await manager.broadcast_to_user(email, payload)
    
    @classmethod
    async def handle_create(cls, conn, task_data: dict, websocket: WebSocket):
        '''Handles the creation of a new task.'''
        required = ['name', 'status', 'chat_id']
        if not all(field in task_data for field in required):
            await websocket.send_json({'error': 'Missing required fields'})
            return
        if task_data['status'] not in cls.VALID_STATUSES:
            await websocket.send_json({'error': 'Invalid статус'})
            return

        query, values = QueryBuilder._build_insert(task_data)
        try:
            created = await conn.fetchrow(query, *values)
            task_dict = dict(created)
            if task_dict.get('deadline'):
                task_dict['deadline'] = int(task_dict['deadline'].timestamp() * 1000)
            await TaskWebSocketHandler._listen_to_notifications(task_dict, 'INSERT')
            await websocket.send_json({'message': 'Task created successfully'})
        except Exception as e:
            await websocket.send_json({'error': str(e)})

    @classmethod
    async def handle_update(cls, conn, task_id: Any, task_payload: dict, websocket: WebSocket):
        '''Handles the update of an existing task.'''
        query, params = QueryBuilder._build_update(task_id, task_payload)
        if not query:
            await websocket.send_json({'error': 'No fields to update'})
            return
        if 'status' in task_payload and task_payload['status'] not in cls.VALID_STATUSES:
            await websocket.send_json({'error': 'Invalid статус'})
            return

        try:
            old_task = await conn.fetchrow("SELECT executors FROM tasks WHERE id = $1", task_id)
            old_executors = list(old_task['executors']) if old_task else []
            await conn.execute(query, *params)

            payload = dict(task_payload)
            payload['id'] = task_id
            await TaskWebSocketHandler._listen_to_notifications(payload, 'UPDATE', old_executors)
        except Exception as e:
            await websocket.send_json({'error': str(e)})

    @staticmethod
    async def handle_delete(conn, task_id: Any, websocket: WebSocket):
        '''Handles the deletion of a task.'''
        try:
            await conn.execute("DELETE FROM tasks WHERE id = $1", task_id)
            await TaskWebSocketHandler._listen_to_notifications({'id': task_id}, 'DELETE')
        except Exception as e:
            await websocket.send_json({'error': str(e)})

@router.websocket("/ws/chats/{chat_id}/tasks")
async def chat_tasks_websocket(websocket: WebSocket, chat_id: str):
    '''Handles WebSocket connections for chat task updates.'''
    await manager.connect_chat(websocket, chat_id)
    try:
        pool = websocket.app.state.db_pool
        await manager.send_initial_chat_tasks(websocket, chat_id, pool)
        while True:
            data = await websocket.receive_json()
            action = data.get('action')
            if action not in ['create', 'update', 'delete']:
                await websocket.send_json({'error': 'Invalid action'})
                continue

            async with pool.acquire() as conn:
                if action == 'create':
                    await TaskWebSocketHandler.handle_create(conn, data.get('task', {}), websocket)
                elif action == 'update':
                    if 'id' not in data:
                        await websocket.send_json({'error': 'Missing task id'})
                        continue
                    await TaskWebSocketHandler.handle_update(conn, data['id'], data.get('task', {}), websocket)
                else:  # delete
                    task = data.get('task', {})
                    if 'id' not in task:
                        await websocket.send_json({'error': 'Missing task id'})
                        continue
                    await TaskWebSocketHandler.handle_delete(conn, task['id'], websocket)
    except WebSocketDisconnect:
        await manager.disconnect_chat(websocket, chat_id)

@router.websocket("/ws/users/{user_email}/tasks")
async def user_tasks_websocket(websocket: WebSocket, user_email: str):
    '''Handles WebSocket connections for user task updates.'''
    await manager.connect_user(websocket, user_email)
    try:
        pool = websocket.app.state.db_pool
        await manager.send_initial_user_tasks(websocket, user_email, pool)
        while True:
            data = await websocket.receive_json()
            action = data.get('action')
            if action not in ['create', 'update', 'delete']:
                await websocket.send_json({'error': 'Invalid action'})
                continue

            async with pool.acquire() as conn:
                if action == 'create':
                    await TaskWebSocketHandler.handle_create(conn, data.get('task', {}), websocket)
                elif action == 'update':
                    if 'id' not in data:
                        await websocket.send_json({'error': 'Missing task id'})
                        continue
                    await TaskWebSocketHandler.handle_update(conn, data['id'], data.get('task', {}), websocket)
                else:  # delete
                    task = data.get('task', {})
                    if 'id' not in task:
                        await websocket.send_json({'error': 'Missing task id'})
                        continue
                    await TaskWebSocketHandler.handle_delete(conn, task['id'], websocket)
    except WebSocketDisconnect:
        await manager.disconnect_user(websocket, user_email)