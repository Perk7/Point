from fastapi import WebSocket, WebSocketDisconnect
from fastapi.routing import APIRouter
from asyncpg import Pool
import json
import asyncio
from collections import defaultdict
from datetime import datetime

from user_crud import get_users_list

async def get_tasks_with_users(tasks):
    all_emails = set()
    for task in tasks:
        executors = task.get('executors', [])
        all_emails.update(executors)
            
    users = await get_users_list(list(all_emails))
    if not users:
        return tasks
    user_map = {user['email']: dict(user) for user in users}
    
    task_list = []
    for task in tasks:
        task_dict = dict(task)
        executors_emails = task_dict.get('executors', [])
        task_executors = [user_map[email] for email in executors_emails if email in user_map]
        task_dict['executors'] = task_executors
        
        if 'deadline' in task and task['deadline']:
            if isinstance(task['deadline'], datetime):
                task_dict['deadline'] = int(task_dict['deadline'].timestamp())*1000
            else:
                task_dict['deadline'] = int(task_dict['deadline'])
            
        task_list.append(task_dict)
        
    return task_list

class ConnectionManager:
    def __init__(self):
        self.active_chat_connections = defaultdict(list)
        self.active_user_connections = defaultdict(list)
        self.chat_lock = asyncio.Lock()
        self.user_lock = asyncio.Lock()

    async def connect_chat(self, websocket: WebSocket, chat_id: str):
        await websocket.accept()
        async with self.chat_lock:
            self.active_chat_connections[chat_id].append(websocket)

    async def disconnect_chat(self, websocket: WebSocket, chat_id: str):
        async with self.chat_lock:
            self.active_chat_connections[chat_id].remove(websocket)

    async def connect_user(self, websocket: WebSocket, user_email: str):
        await websocket.accept()
        async with self.user_lock:
            self.active_user_connections[user_email].append(websocket)

    async def disconnect_user(self, websocket: WebSocket, user_email: str):
        async with self.user_lock:
            self.active_user_connections[user_email].remove(websocket)
            
    async def send_initial_chat_tasks(self, websocket: WebSocket, chat_id: str, pool: Pool):
        async with pool.acquire() as conn:
            tasks = await conn.fetch("SELECT * FROM tasks WHERE chat_id = $1", chat_id)
            tasks_list = await get_tasks_with_users(tasks)
            
            await websocket.send_json({
                'operation': 'INITIAL',
                'data': tasks_list
            })       

    async def send_initial_user_tasks(self, websocket: WebSocket, user_email: str, pool: Pool):
        async with pool.acquire() as conn:
            tasks = await conn.fetch("SELECT * FROM tasks WHERE $1 = ANY(executors)", user_email)
            tasks_list = await get_tasks_with_users(tasks)
            
            await websocket.send_json({
                'operation': 'INITIAL',
                'data': tasks_list
            })

    async def broadcast_to_chat(self, chat_id: str, message: str):
        async with self.chat_lock:
            for connection in self.active_chat_connections.get(chat_id, []):
                try:
                    await connection.send_text(message)
                except WebSocketDisconnect:
                    pass

    async def broadcast_to_user(self, user_email: str, message: str):
        async with self.user_lock:
            for connection in self.active_user_connections.get(user_email, []):
                try:
                    await connection.send_text(message)
                except WebSocketDisconnect:
                    pass

manager = ConnectionManager()
router = APIRouter()

@router.websocket("/ws/chats/{chat_id}/tasks")
async def chat_tasks_websocket(websocket: WebSocket, chat_id: str):
    await manager.connect_chat(websocket, chat_id)
    try:
        await manager.send_initial_chat_tasks(websocket, chat_id, websocket.app.state.db_pool)
        
        while True:
            data = await websocket.receive_json()
            action = data.get('action')
            if action not in ['create', 'update', 'delete']:
                await websocket.send_json({'error': 'Invalid action'})
                continue

            pool = websocket.app.state.db_pool
            async with pool.acquire() as conn:
                if action == 'create':
                    task_data = data.get('task')
                    required = ['name', 'status', 'chat_id']
                    if not all(field in task_data for field in required):
                        await websocket.send_json({'error': 'Missing required fields'})
                        continue
                    if task_data['status'] not in ['ToDo', 'In progress', 'Done', 'Backlog']:
                        await websocket.send_json({'error': 'Invalid статус'})
                        continue
                    
                    # Формируем списки для динамического INSERT
                    columns = ['name', 'status', 'chat_id']
                    values = [task_data['name'], task_data['status'], task_data['chat_id']]
                    
                    # Обрабатываем необязательные поля
                    optional_fields = [
                        ('descr', 'descr', lambda x: x),
                        ('executors', 'executors', lambda x: x),
                        ('deadline', 'deadline', lambda x: datetime.fromtimestamp(int(x) / 1000) if x else None),
                        ('progress', 'progress', lambda x: x)
                    ]
                    
                    for data_field, db_column, converter in optional_fields:
                        if data_field in task_data:
                            columns.append(db_column)
                            converted_value = converter(task_data[data_field])
                            values.append(converted_value)
                    
                    # Формируем и выполняем SQL-запрос
                    columns_str = ', '.join(columns)
                    placeholders = ', '.join([f'${i+1}' for i in range(len(values))])
                    query = f"INSERT INTO tasks ({columns_str}) VALUES ({placeholders}) RETURNING *"
    
                    try:
                        created_task = await conn.fetchrow(query, *values)
                        task_dict = dict(created_task)
                        
                        if task_dict.get('deadline'):
                            task_dict['deadline'] = int(task_dict['deadline'].timestamp() * 1000)
                        
                        await listen_to_notifications(task_dict, 'INSERT')
                        await websocket.send_json({'message': 'Task created successfully'})
                    except Exception as e:
                        await websocket.send_json({'error': str(e)})
                elif action == 'update':
                    if 'id' not in data:
                        await websocket.send_json({'error': 'Missing task id'})
                        continue
                    updates = []
                    params = []
                    valid_fields = ['name', 'descr', 'executors', 'deadline', 'status', 'progress']
                    
                    id = data['id']
                    data = data.get('task')
                    for field in valid_fields:
                        if field in data:
                            updates.append(f"{field} = ${len(updates)+1}")
                            params.append(datetime.fromtimestamp(int(data[field] / 1000)) if field == 'deadline' else data[field])
                    
                    if not updates:
                        await websocket.send_json({'error': 'No fields to update'})
                        continue
                    if 'status' in data and data['status'] not in ['ToDo', 'In progress', 'Done', 'Backlog']:
                        await websocket.send_json({'error': 'Invalid статус'})
                        continue
                    params.append(id)
                    query = f"UPDATE tasks SET {', '.join(updates)} WHERE id = ${len(updates)+1}"
                    try:
                        await conn.execute(query, *params)
                        await listen_to_notifications(data, 'UPDATE')
                    except Exception as e:
                        await websocket.send_json({'error': str(e)})
                elif action == 'delete':
                    data = data.get('task')
                    if 'id' not in data:
                        await websocket.send_json({'error': 'Missing task id'})
                        continue
                    try:
                        await conn.execute("DELETE FROM tasks WHERE id = $1", data['id'])
                        await listen_to_notifications(data, 'DELETE')
                    except Exception as e:
                        await websocket.send_json({'error': str(e)})
    except WebSocketDisconnect:
        await manager.disconnect_chat(websocket, chat_id)

# WebSocket для пользователя
@router.websocket("/ws/users/{user_email}/tasks")
async def user_tasks_websocket(websocket: WebSocket, user_email: str):
    await manager.connect_user(websocket, user_email)
    try:
        await manager.send_initial_user_tasks(websocket, user_email, websocket.app.state.db_pool)
        
        while True:
            data = await websocket.receive_json()
            action = data.get('action')
            if action not in ['create', 'update', 'delete']:
                await websocket.send_json({'error': 'Invalid action'})
                continue
            
            pool = websocket.app.state.db_pool
            async with pool.acquire() as conn:
                if action == 'create':
                    task_data = data.get('task')
                    required = ['name', 'status', 'chat_id']
                    if not all(field in task_data for field in required):
                        await websocket.send_json({'error': 'Missing required fields'})
                        continue
                    if task_data['status'] not in ['ToDo', 'In progress', 'Done', 'Backlog']:
                        await websocket.send_json({'error': 'Invalid статус'})
                        continue
                    
                    # Формируем списки для динамического INSERT
                    columns = ['name', 'status', 'chat_id']
                    values = [task_data['name'], task_data['status'], task_data['chat_id']]
                    
                    # Обрабатываем необязательные поля
                    optional_fields = [
                        ('descr', 'descr', lambda x: x),
                        ('executors', 'executors', lambda x: x),
                        ('deadline', 'deadline', lambda x: datetime.fromtimestamp(int(x) / 1000) if x else None),
                        ('progress', 'progress', lambda x: x)
                    ]
                    
                    for data_field, db_column, converter in optional_fields:
                        if data_field in task_data:
                            columns.append(db_column)
                            converted_value = converter(task_data[data_field])
                            values.append(converted_value)
                    
                    # Формируем и выполняем SQL-запрос
                    columns_str = ', '.join(columns)
                    placeholders = ', '.join([f'${i+1}' for i in range(len(values))])
                    query = f"INSERT INTO tasks ({columns_str}) VALUES ({placeholders}) RETURNING *"
    
                    try:
                        created_task = await conn.fetchrow(query, *values)
                        task_dict = dict(created_task)
                        
                        if task_dict.get('deadline'):
                            task_dict['deadline'] = int(task_dict['deadline'].timestamp() * 1000)
                        
                        await listen_to_notifications(task_dict, 'INSERT')
                        await websocket.send_json({'message': 'Task created successfully'})
                    except Exception as e:
                        await websocket.send_json({'error': str(e)})
                elif action == 'update':
                    if 'id' not in data:
                        await websocket.send_json({'error': 'Missing task id'})
                        continue
                    updates = []
                    params = []
                    valid_fields = ['name', 'descr', 'executors', 'deadline', 'status', 'progress']
                    
                    id = data['id']
                    data = data.get('task')
                    for field in valid_fields:
                        if field in data:
                            updates.append(f"{field} = ${len(updates)+1}")
                            params.append(datetime.fromtimestamp(int(data[field] / 1000)) if field == 'deadline' else data[field])
                    
                    if not updates:
                        await websocket.send_json({'error': 'No fields to update'})
                        continue
                    if 'status' in data and data['status'] not in ['ToDo', 'In progress', 'Done', 'Backlog']:
                        await websocket.send_json({'error': 'Invalid статус'})
                        continue
                    params.append(id)
                    query = f"UPDATE tasks SET {', '.join(updates)} WHERE id = ${len(updates)+1}"
                    try:
                        await conn.execute(query, *params)
                        await listen_to_notifications(data, 'UPDATE')
                    except Exception as e:
                        await websocket.send_json({'error': str(e)})
                elif action == 'delete':
                    data = data.get('task')
                    if 'id' not in data:
                        await websocket.send_json({'error': 'Missing task id'})
                        continue
                    try:
                        await conn.execute("DELETE FROM tasks WHERE id = $1", data['id'])
                        await listen_to_notifications(data, 'DELETE')
                    except Exception as e:
                        await websocket.send_json({'error': str(e)})
    except WebSocketDisconnect:
        await manager.disconnect_user(websocket, user_email)

async def listen_to_notifications(data, event):
    tasks_data = await get_tasks_with_users([data])
    tasks_data = tasks_data[0]
    updated_payload = {
        'operation': event,
        'data': tasks_data
    }
            
    chat_id = tasks_data.get('chat_id')
    if chat_id is not None:
        await manager.broadcast_to_chat(chat_id, json.dumps(updated_payload))
            
    executors_emails = data.get('executors', [])
    for email in executors_emails:
        await manager.broadcast_to_user(email, json.dumps(updated_payload))