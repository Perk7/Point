from typing import Optional, Any, Dict
import json
from datetime import datetime, timezone
import uuid

from fastapi import APIRouter, Request, Response, HTTPException, Cookie, Header, UploadFile, Form
import httpx

from serializers import transform_postgres_record
from utils import fetch_users_info
from connections import chat_list_connections

from chats_routes.auth_middleware import auth_middleware
from chats_routes.request_types import СreateChatRequest

api_router = APIRouter()

@api_router.post("/chats/")
async def create_chat(
                request: СreateChatRequest, 
                server_request: Request, 
                response: Response, 
                refresh_token: Optional[str] = Cookie(default=None), 
                authorization: str = Header() 
            ) -> Dict[str, Any]:
    
    ''' Create a new chat and notify members via WebSocket '''
    email = request.email
    payload = request.payload.model_dump()
    db = server_request.app.state.db
    
    now = int(datetime.now(timezone.utc).timestamp()) * 1000
    chat_id = str(uuid.uuid4())
    
    token = await auth_middleware(email, response, refresh_token, authorization)

    try:
        # Insert chat with admin as creator
        query = """
            INSERT INTO chats (id, name, description, avatar, admin, members, created_at, updated_at)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
        """
        await db.execute(
            query,
            chat_id,
            payload.get('name', ''),
            payload.get('description', ''),
            payload.get('avatar'),
            email,  # Creator is admin
            payload.get('members', []),
            now,
            now
        )
        
        # Initialize unread counts for all members
        for member in payload.get('members', []):
            await db.execute(
                "INSERT INTO unread_counts (chat_id, user_email, count) VALUES ($1, $2, 0)",
                chat_id,
                member
            )
    except Exception as e:
        print(f"Error creating chat: {e} {payload.get('description', '')}")
        raise HTTPException(status_code=500, detail="Server error")

    result = {"chat": {
        "id": chat_id,
        "name": payload.get('name', ''),
        "description": payload.get('description', ''),
        "avatar": payload.get('avatar'),
        "admin": email,
        "members": await fetch_users_info(payload.get('members', [])),
        "created_at": now,
        "updated_at": now,
        "last_updated_message_id": None,
        "unreadCounts": {member: 0 for member in payload.get('members', [])}
    }}
    result['token'] = token

    # Notify members via WebSocket
    emails = payload.get('members', [])
    for email_key, conns in list(chat_list_connections.items()):
        if email_key in emails:
            for ws in list(conns):
                try:
                    await ws.send_json({"type": "chat_insert", "id": chat_id, "data": result["chat"]})
                except RuntimeError:
                    continue

    return result

@api_router.put("/chats/")
async def edit_chat(
                server_request: Request, 
                response: Response, 
                email: str = Form(...), 
                chat_id: str = Form(...), 
                payload: str = Form(...), 
                avatar: Optional[UploadFile] = None,
                refresh_token: Optional[str] = Cookie(default=None), 
                authorization: str = Header() 
            ) -> Dict[str, Any]:
    
    ''' Edit an existing chat, optionally updating its avatar '''
    payload_dict = json.loads(payload)
    token = await auth_middleware(email, response, refresh_token, authorization)
    db = server_request.app.state.db
    
    payload_dict.pop('id', None)
    payload_dict.pop('updated_at', None)
    payload_dict.pop('_id', None)

    try:
        # Check if user is the admin of this chat
        chat_row = await db.fetchrow("SELECT admin FROM chats WHERE id = $1", chat_id)
        if not chat_row or chat_row['admin'] != email:
            raise HTTPException(status_code=403, detail="Only chat admin can edit this chat")
        # Handle avatar
        if payload_dict.get('avatar') == 'clear':
            payload_dict['avatar'] = None
        elif avatar:
            payload_dict['avatar'] = await server_request.app.state.cloud_api.save_chat_avatar(chat_id, avatar)

        # Update chat
        now = int(datetime.now(timezone.utc).timestamp()) * 1000
        
        # Build dynamic update query
        set_clauses = []
        values = []
        idx = 1
        
        for key, value in payload_dict.items():
            set_clauses.append(f"{key} = ${idx}")
            values.append(value)
            idx += 1
        
        set_clauses.append(f"updated_at = ${idx}")
        values.append(now)
        idx += 1
        
        values.append(chat_id)
        
        query = f"UPDATE chats SET {', '.join(set_clauses)} WHERE id = ${idx} RETURNING *"
        result_row = await db.fetchrow(query, *values)
        
        if not result_row:
            raise HTTPException(status_code=404, detail="Chat not found")
        
        chat_data = transform_postgres_record(result_row)
        chat_data['members'] = await fetch_users_info(chat_data.get('members', []))
        
        # Get unread counts
        unread_rows = await db.fetch(
            "SELECT user_email, count FROM unread_counts WHERE chat_id = $1",
            chat_id
        )
        chat_data['unreadCounts'] = {row['user_email']: row['count'] for row in unread_rows}
        
        # Get last message if exists
        if chat_data.get('last_updated_message_id'):
            msg_row = await db.fetchrow(
                "SELECT * FROM messages WHERE id = $1",
                chat_data['last_updated_message_id']
            )
            if msg_row:
                chat_data['lastUpdated'] = transform_postgres_record(msg_row)

        result = {"chat": chat_data}
        result['token'] = token

        return result
    except Exception as e:
        print(f"Error editing chat: {e}")
        raise HTTPException(status_code=500, detail="Server error")

@api_router.delete("/chats/{email}/{chat_id}")
async def delete_chat(
                email: str, 
                chat_id: str, 
                request: Request, 
                response: Response, 
                refresh_token: Optional[str] = Cookie(default=None), 
                authorization: str = Header() 
            ) -> Dict[str, Any]:
    
    ''' Delete a chat and its messages, and notify the database service '''
    token = await auth_middleware(email, response, refresh_token, authorization)
    db = request.app.state.db
    
    try:
        # Check if user is the admin of this chat
        chat_row = await db.fetchrow("SELECT admin FROM chats WHERE id = $1", chat_id)
        if not chat_row or chat_row['admin'] != email:
            raise HTTPException(status_code=403, detail="Only chat admin can delete this chat")
        
        await request.app.state.cloud_api.delete_chat_avatar(chat_id)
        
        # Delete chat (messages will be deleted cascade)
        result = await db.execute(
            "DELETE FROM chats WHERE id = $1",
            chat_id
        )
        
        if result == "DELETE 0":
            raise HTTPException(status_code=404, detail="Chat not found")

        # Notify database service
        try:
            async with httpx.AsyncClient() as client:
                await client.delete(f"{request.app.state.db_api}/tasks/{chat_id}")
        except httpx.RequestError:
            pass
            
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error deleting chat: {e}")
        raise HTTPException(status_code=500, detail="Server error")

    result = {"id": chat_id}
    result['token'] = token
    return result