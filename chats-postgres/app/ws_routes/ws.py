from fastapi import APIRouter, WebSocket, WebSocketDisconnect
import json
import asyncio
import os
import httpx

from serializers import transform_postgres_record
from utils import fetch_users_info, transform_unread_counts
from connections import chat_list_connections, chat_conns

from ws_routes.ws_utils import ws_accept_and_get_init, add_connection, remove_connection, safe_send_json
from ws_routes.helpers import detect_changed_fields
from ws_routes.logger import ws_logger, KEEP_ALIVE_INTERVAL, log_connection, log_action, log_error, log_broadcast

ws_router = APIRouter()

MESSAGE_PAGE_LIMIT = 100
BACK_AUTH_URL = os.getenv('BACK_AUTH_HOST', '')


async def _verify_ws_access(email: str, token: str, refresh_token: str) -> bool:
    if not BACK_AUTH_URL:
        return False
    if not token:
        return False
    auth_header = token if token.lower().startswith("bearer ") else f"Bearer {token}"
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{BACK_AUTH_URL}/verify-token",
                json={"email": email},
                headers={"Authorization": auth_header},
                cookies={"refresh_token": refresh_token} if refresh_token else {},
            )
    except httpx.RequestError:
        return False
    return resp.status_code == 200

@ws_router.websocket('/chats')
async def ws_chats(ws: WebSocket):
    ''' WebSocket endpoint for managing chat list connections and sending initial chat data '''
    ws_logger.info("New WebSocket connection request for /chats endpoint")
    db = ws.app.state.db
    email = ''
    try:
        ws_logger.debug("Accepting WebSocket and waiting for init message...")
        init = await ws_accept_and_get_init(ws)
        email = (init.get('email') or '').strip().lower()
        token = (init.get('token') or '').strip()
        refresh_token = (ws.cookies or {}).get('refresh_token')
        ws_logger.info(f"Received init for chat list: email={email}")
        
        if not email:
            ws_logger.warning("Invalid init data - no email provided")
            await ws.close(code=1008)
            return

        add_connection(chat_list_connections, email, ws)
        log_connection(email, 'chat_list', 'connected')

        # Fetch all chats where email is a member
        try:
            ws_logger.debug(f"Fetching all chats for user {email}")
            chats_rows = await db.fetch(
                "SELECT * FROM chats WHERE $1 = ANY(members) ORDER BY updated_at DESC",
                email
            )
            ws_logger.debug(f"Found {len(chats_rows)} chats for user {email}")
        except Exception as e:
            log_error(email, 'chat_list', e, "fetching chats")
            await safe_send_json(ws, {"type": "error", "message": "Failed to fetch chats"})
            return
        
        chats = []
        for chat_row in chats_rows:
            try:
                chat = transform_postgres_record(chat_row)
                chat['members'] = await fetch_users_info(chat.get('members', []))
                
                # Get unread counts for this user
                unread_rows = await db.fetch(
                    "SELECT user_email, count FROM unread_counts WHERE chat_id = $1",
                    chat['id']
                )
                chat['unreadCounts'] = {row['user_email']: row['count'] for row in unread_rows}
                
                # Get last message if exists
                if chat.get('last_updated_message_id'):
                    msg_row = await db.fetchrow(
                        "SELECT * FROM messages WHERE id = $1",
                        chat['last_updated_message_id']
                    )
                    if msg_row:
                        chat['lastUpdated'] = transform_postgres_record(msg_row)
                
                chats.append(chat)
            except Exception as e:
                ws_logger.error(f"Error processing chat row: {e}", exc_info=True)
                continue

        ws_logger.info(f"Sending {len(chats)} chats to user {email}")
        send_result = await safe_send_json(ws, {"type": "init", "chats": chats})
        if not send_result:
            ws_logger.error(f"Failed to send chat list to {email}")
            return
        
        ws_logger.info(f"User '{email}' successfully received chat list")

        # Keep connection alive with periodic pings and handle incoming messages
        while True:
            try:
                # Use timeout to allow keep-alive pings
                data = await asyncio.wait_for(ws.receive_text(), timeout=30)
                # If we receive anything, just continue
            except asyncio.TimeoutError:
                # Send keep-alive ping
                await safe_send_json(ws, {"type": "ping"})
            except WebSocketDisconnect:
                raise
            except Exception as e:
                ws_logger.error(f"Error in chat_list loop: {e}", exc_info=True)
                break

    except WebSocketDisconnect:
        ws_logger.info(f"Client {email} disconnected from chat_list")
        log_connection(email, 'chat_list', 'disconnected')
        remove_connection(chat_list_connections, email, ws)
    except Exception as e:
        pass


@ws_router.websocket('/chat')
async def ws_chat(ws: WebSocket):
    ''' WebSocket endpoint for managing individual chat connections and messages '''
    ws_logger.info("New WebSocket connection request for /chat endpoint")
    db = ws.app.state.db
    chat_id = ''
    email = ''
    try:
        ws_logger.debug("Accepting WebSocket and waiting for init message...")
        init = await ws_accept_and_get_init(ws)
        email = (init.get('email') or '').strip().lower()
        chat_id = (init.get('chat_id') or '').strip()
        token = (init.get('token') or '').strip()
        refresh_token = (ws.cookies or {}).get('refresh_token')
        ws_logger.info(f"Received init: email={email}, chat_id={chat_id}")
        
        if not email or not chat_id:
            ws_logger.warning(f"Invalid init data - email: {email}, chat_id: {chat_id}")
            await ws.close(code=1008)
            return

        # Ensure user can access this chat before opening message stream.
        membership = await db.fetchval(
            "SELECT 1 FROM chats WHERE id = $1 AND $2 = ANY(members)",
            chat_id,
            email,
        )
        if not membership:
            ws_logger.warning(f"Forbidden chat access: email={email}, chat_id={chat_id}")
            await ws.close(code=1008)
            return

        log_connection(email, f'chat[{chat_id}]', 'connected')
        add_connection(chat_conns, chat_id, ws)

        # Fetch last MESSAGE_PAGE_LIMIT messages for this chat
        try:
            ws_logger.debug(f"Fetching messages for chat {chat_id} (limit {MESSAGE_PAGE_LIMIT})")
            msg_rows = await db.fetch(
                "SELECT * FROM messages WHERE chat_id = $1 ORDER BY time DESC LIMIT $2",
                chat_id,
                MESSAGE_PAGE_LIMIT
            )
            ws_logger.debug(f"Found {len(msg_rows)} messages for chat {chat_id}")
        except Exception as e:
            log_error(email, f'chat[{chat_id}]', e, "fetching messages")
            await safe_send_json(ws, {"type": "error", "message": "Failed to fetch messages"})
            return
        
        msgs = [transform_postgres_record(msg) for msg in reversed(msg_rows)]

        ws_logger.info(f"Sending {len(msgs)} messages to user {email} for chat {chat_id}")
        send_result = await safe_send_json(ws, {"type": "init", "messages": msgs})
        if not send_result:
            ws_logger.error(f"Failed to send initial messages to {email} on chat {chat_id}")
            return

        ws_logger.info(f"User '{email}' successfully received {len(msgs)} messages for chat '{chat_id}'")

        # Message processing loop with keep-alive
        while True:
            try:
                data = await asyncio.wait_for(ws.receive_json(), timeout=KEEP_ALIVE_INTERVAL)
                ws_logger.debug(f"Received action from {email}: {data.get('action')}")
            except asyncio.TimeoutError:
                # Send keep-alive ping
                ping_result = await safe_send_json(ws, {"type": "ping"})
                if not ping_result:
                    ws_logger.warning(f"Failed to send keep-alive ping to {email} on chat {chat_id}")
                    break
                continue
            except WebSocketDisconnect:
                raise
            except Exception as e:
                log_error(email, f'chat[{chat_id}]', e, "receiving JSON message")
                break
            
            try:
                action = data.get('action')
                
                if action == 'load_previous':
                    oldest_time = data.get('oldest_time')
                    if not oldest_time:
                        await safe_send_json(ws, {"type": "error", "message": "Missing oldest_time"})
                        log_action(email, chat_id, 'load_previous', 'failed', 'missing oldest_time')
                        continue

                    try:
                        previous_msg_rows = await db.fetch(
                            "SELECT * FROM messages WHERE chat_id = $1 AND time < $2 ORDER BY time DESC LIMIT $3",
                            chat_id,
                            oldest_time,
                            MESSAGE_PAGE_LIMIT
                        )
                        transformed_previous = [transform_postgres_record(msg) for msg in reversed(previous_msg_rows)]
                        await safe_send_json(ws, {"type": "previous_messages", "messages": transformed_previous})
                        log_action(email, chat_id, 'load_previous', 'success', f"loaded {len(transformed_previous)} messages")
                    except Exception as e:
                        log_error(email, f'chat[{chat_id}]', e, "load_previous action")
                        await safe_send_json(ws, {"type": "error", "message": "Failed to load previous messages"})

                elif action == 'add':
                    msg = data.get('message')
                    if not msg:
                        await safe_send_json(ws, {"type": "error", "message": "Missing message data"})
                        continue
                    sender = (msg.get('sender') or '').strip().lower()
                    if sender != email:
                        await safe_send_json(ws, {"type": "error", "message": "Sender mismatch"})
                        log_action(email, chat_id, 'add', 'failed', 'sender mismatch')
                        continue
                    
                    try:
                        # Insert message
                        insert_query = """
                            INSERT INTO messages (id, chat_id, sender, content, time, read_by, created_at, updated_at)
                            VALUES (gen_random_uuid(), $1, $2, $3, $4, $5, $6, $7)
                            RETURNING id
                        """
                        msg_result = await db.fetchval(
                            insert_query,
                            chat_id,
                            sender,
                            msg.get('content'),
                            msg.get('time'),
                            [],
                            msg.get('time'),
                            msg.get('time')
                        )
                        
                        # Update chat's last_updated_message_id and increment unread counts for all members except sender
                        chat_row = await db.fetchrow(
                            "SELECT members FROM chats WHERE id = $1",
                            chat_id
                        )
                        
                        if chat_row:
                            members = chat_row['members']
                            # Update chat's last_updated_message_id
                            await db.execute(
                                "UPDATE chats SET last_updated_message_id = $1, updated_at = $2 WHERE id = $3",
                                msg_result,
                                msg.get('time'),
                                chat_id
                            )
                            
                            # Increment unread counts for all members except sender
                            for member in members:
                                if member != sender:
                                    await db.execute(
                                        """
                                        INSERT INTO unread_counts (chat_id, user_email, count) 
                                        VALUES ($1, $2, 1)
                                        ON CONFLICT (chat_id, user_email) 
                                        DO UPDATE SET count = unread_counts.count + 1
                                        """,
                                        chat_id,
                                        member
                                    )
                            
                            log_action(email, chat_id, 'add', 'success', f"message_id={msg_result}")
                    except Exception as e:
                        log_error(email, f'chat[{chat_id}]', e, "add message action")
                        await safe_send_json(ws, {"type": "error", "message": "Failed to add message"})

                elif action == 'update':
                    msg = data.get('message')
                    if not msg:
                        await safe_send_json(ws, {"type": "error", "message": "Missing message data"})
                        continue
                    
                    try:
                        mid = msg.get('id')
                        message_row = await db.fetchrow(
                            "SELECT sender FROM messages WHERE id = $1 AND chat_id = $2",
                            mid,
                            chat_id,
                        )
                        if not message_row:
                            await safe_send_json(ws, {"type": "error", "message": "Message not found"})
                            continue
                        if (message_row['sender'] or '').strip().lower() != email:
                            await safe_send_json(ws, {"type": "error", "message": "Forbidden"})
                            log_action(email, chat_id, 'update', 'failed', f"forbidden message_id={mid}")
                            continue
                        await db.execute(
                            "UPDATE messages SET content = $1, updated_at = $2 WHERE id = $3",
                            msg.get('content'),
                            msg.get('updated_at', msg.get('time')),
                            mid
                        )
                        log_action(email, chat_id, 'update', 'success', f"message_id={mid}")
                    except Exception as e:
                        log_error(email, f'chat[{chat_id}]', e, "update message action")
                        await safe_send_json(ws, {"type": "error", "message": "Failed to update message"})

                elif action == 'delete':
                    try:
                        mid = data.get('id')
                        if not mid:
                            await safe_send_json(ws, {"type": "error", "message": "Missing message id"})
                            continue

                        message_row = await db.fetchrow(
                            "SELECT * FROM messages WHERE id = $1 AND chat_id = $2",
                            mid,
                            chat_id,
                        )
                        if not message_row:
                            ws_logger.warning(f"Message {mid} not found for deletion")
                            continue

                        chat_row = await db.fetchrow(
                            "SELECT members, last_updated_message_id FROM chats WHERE id = $1",
                            chat_id
                        )
                        if not chat_row:
                            ws_logger.warning(f"Chat {chat_id} not found")
                            continue

                        sender = message_row['sender']
                        if (sender or '').strip().lower() != email:
                            await safe_send_json(ws, {"type": "error", "message": "Forbidden"})
                            log_action(email, chat_id, 'delete', 'failed', f"forbidden message_id={mid}")
                            continue
                        members = chat_row['members']
                        read_by = message_row.get('read_by', [])
                        read_users = set(read_by) if read_by else set()
                        unread_members = [m for m in members if m not in read_users and m != sender]

                        # Decrement unread counts for unread members
                        if unread_members:
                            for member in unread_members:
                                await db.execute(
                                    """
                                    UPDATE unread_counts 
                                    SET count = GREATEST(count - 1, 0)
                                    WHERE chat_id = $1 AND user_email = $2
                                    """,
                                    chat_id,
                                    member
                                )

                        # Delete message
                        await db.execute(
                            "DELETE FROM messages WHERE id = $1",
                            mid
                        )

                        # Update chat's last_updated_message_id if this was the last message
                        if str(chat_row["last_updated_message_id"]) == str(mid):
                            previous_message = await db.fetchrow(
                                "SELECT id FROM messages WHERE chat_id = $1 ORDER BY time DESC LIMIT 1",
                                chat_id
                            )
                            new_last_updated = previous_message['id'] if previous_message else None
                            
                            await db.execute(
                                "UPDATE chats SET last_updated_message_id = $1 WHERE id = $2",
                                new_last_updated,
                                chat_id
                            )
                        
                        log_action(email, chat_id, 'delete', 'success', f"message_id={mid}")
                    except Exception as e:
                        log_error(email, f'chat[{chat_id}]', e, "delete message action")
                        await safe_send_json(ws, {"type": "error", "message": "Failed to delete message"})

                elif action == 'read':
                    try:
                        message_ids = data.get('messages', [])
                        if not isinstance(message_ids, list):
                            await safe_send_json(ws, {"type": "error", "message": "messageIds must be a list"})
                            continue

                        # Update read_by for messages that email hasn't read yet
                        updated_count = 0
                        for msg_id in message_ids:
                            msg_row = await db.fetchrow(
                                "SELECT read_by FROM messages WHERE id = $1 AND chat_id = $2",
                                msg_id,
                                chat_id,
                            )
                            
                            if msg_row:
                                read_by = msg_row['read_by'] or []
                                if email not in read_by:
                                    read_by_list = list(read_by) + [email]
                                    await db.execute(
                                        "UPDATE messages SET read_by = $1 WHERE id = $2 AND chat_id = $3",
                                        read_by_list,
                                        msg_id,
                                        chat_id,
                                    )
                                    updated_count += 1

                        # Decrement unread count for this user
                        count = len(message_ids)
                        await db.execute(
                            """
                            UPDATE unread_counts 
                            SET count = GREATEST(count - $1, 0)
                            WHERE chat_id = $2 AND user_email = $3
                            """,
                            count,
                            chat_id,
                            email
                        )
                        
                        log_action(email, chat_id, 'read', 'success', f"marked {count} messages as read")

                        # Broadcast read receipts to all connections in this chat immediately
                        try:
                            for conn in list(chat_conns.get(chat_id, [])):
                                await safe_send_json(conn, {
                                    "type": 'messages_read',
                                    "email": email,
                                    "messages": message_ids
                                })
                        except Exception as _e:
                            ws_logger.debug(f"Failed to broadcast immediate read receipts: {_e}")
                        # Also notify chat-list subscribers about updated chat (unread counts etc.)
                        try:
                            # Fetch latest chat info and unread counts
                            chat_row = await db.fetchrow(
                                "SELECT * FROM chats WHERE id = $1",
                                chat_id
                            )
                            if chat_row:
                                members = chat_row['members'] or []
                                chat_doc = transform_postgres_record(chat_row)
                                chat_doc['members'] = await fetch_users_info(members)

                                unread_rows = await db.fetch(
                                    "SELECT user_email, count FROM unread_counts WHERE chat_id = $1",
                                    chat_id
                                )
                                chat_doc['unreadCounts'] = {r['user_email']: r['count'] for r in unread_rows}

                                # Refresh lastUpdated message from DB so its read_by includes our recent updates
                                if chat_doc.get('last_updated_message_id'):
                                    try:
                                        msg_row = await db.fetchrow(
                                            "SELECT * FROM messages WHERE id = $1",
                                            chat_doc['last_updated_message_id']
                                        )
                                        if msg_row:
                                            chat_doc['lastUpdated'] = transform_postgres_record(msg_row)
                                    except Exception as _e:
                                        ws_logger.debug(f"Failed to fetch lastUpdated message: {_e}")

                                # Build changed object: always send unreadCounts, include lastUpdated when available
                                changed = {'unreadCounts': chat_doc['unreadCounts']}
                                if 'lastUpdated' in chat_doc:
                                    changed['lastUpdated'] = chat_doc['lastUpdated']

                                payload = {
                                    "type": "chat_update",
                                    "id": chat_id,
                                    "data": {"full": chat_doc, "updated": changed}
                                }

                                # Send update to every member's chat-list connections
                                for member in members:
                                    for conn in list(chat_list_connections.get(member, [])):
                                        try:
                                            await safe_send_json(conn, payload)
                                        except Exception as _e:
                                            ws_logger.debug(f"Failed sending chat_update to {member}: {_e}")

                                ws_logger.debug(f"Broadcasted chat_update for chat {chat_id} after read by {email}")
                        except Exception as _e:
                            ws_logger.debug(f"Failed to broadcast chat_update to chat list: {_e}")
                    except Exception as e:
                        log_error(email, f'chat[{chat_id}]', e, "read messages action")
                        await safe_send_json(ws, {"type": "error", "message": "Failed to mark messages as read"})
                
                    
                        
                else:
                    ws_logger.warning(f"Unknown action '{action}' from {email} on chat {chat_id}")

            except Exception as e:
                log_error(email, f'chat[{chat_id}]', e, "processing message action")

    except WebSocketDisconnect:
        ws_logger.info(f"Client {email} disconnected from chat {chat_id}")
        log_connection(email, f'chat[{chat_id}]', 'disconnected')
        remove_connection(chat_conns, chat_id, ws)
    except Exception as e:
        ws_logger.error(f"Unexpected error in ws_chat for {email} on {chat_id}: {e}", exc_info=True)
        remove_connection(chat_conns, chat_id, ws)
