from typing import Optional, Any, Dict
import json
from datetime import datetime, timezone
import uuid
from urllib.parse import urlparse
from fastapi import (
    APIRouter,
    Request,
    Response,
    HTTPException,
    Cookie,
    Header,
    UploadFile,
    Form,
)
import httpx

from serializers import transform_postgres_record
from utils import fetch_users_info
from connections import chat_list_connections
from ws_routes.ws_utils import safe_send_json

from chats_routes.auth_middleware import auth_middleware
from chats_routes.request_types import CreateChatRequest, LeaveChatRequest
from chats_routes.planka_sync import sync_chat_to_planka, delete_chat_from_planka

api_router = APIRouter()


def _normalize_members(raw_members: list[str]) -> list[str]:
    normalized = []
    seen = set()
    for member in raw_members or []:
        value = str(member).strip().lower()
        if value and value not in seen:
            normalized.append(value)
            seen.add(value)
    return normalized


async def _upsert_link(
    conn,
    *,
    chat_id: str,
    project_id: str,
    board_id: str,
    admin_email: Optional[str],
):
    synced_at = int(datetime.now(timezone.utc).timestamp()) * 1000
    await conn.execute(
        """
        INSERT INTO chat_planka_links (chat_id, planka_project_id, planka_board_id, last_admin_email, synced_at)
        VALUES ($1, $2, $3, $4, $5)
        ON CONFLICT (chat_id)
        DO UPDATE SET
          planka_project_id = EXCLUDED.planka_project_id,
          planka_board_id = EXCLUDED.planka_board_id,
          last_admin_email = EXCLUDED.last_admin_email,
          synced_at = EXCLUDED.synced_at
        """,
        chat_id,
        str(project_id),
        str(board_id),
        admin_email,
        synced_at,
    )


async def _build_chat_payload(conn, chat_row):
    chat_data = transform_postgres_record(chat_row)
    chat_id = chat_data["id"]
    chat_data["members"] = await fetch_users_info(chat_data.get("members", []))

    unread_rows = await conn.fetch(
        "SELECT user_email, count FROM unread_counts WHERE chat_id = $1",
        chat_id,
    )
    chat_data["unreadCounts"] = {row["user_email"]: row["count"] for row in unread_rows}

    if chat_data.get("last_updated_message_id"):
        msg_row = await conn.fetchrow(
            "SELECT * FROM messages WHERE id = $1",
            chat_data["last_updated_message_id"],
        )
        if msg_row:
            chat_data["lastUpdated"] = transform_postgres_record(msg_row)

    return chat_data


def _build_is_group(name: Optional[str], members: list[str]) -> bool:
    return bool((name or "").strip()) or len(members) > 2


async def _notify_chat_removed(chat_id: str, member_emails: list[str]) -> None:
    for member in member_emails:
        for ws in list(chat_list_connections.get(member, [])):
            await safe_send_json(ws, {"type": "chat_delete", "id": chat_id})


async def _sync_single_chat_with_planka(conn, request: Request, chat: dict, link: Optional[dict]):
    chat_id = chat["id"]
    members = _normalize_members(chat.get("members", []))
    if not members:
        return None

    sync_result = await sync_chat_to_planka(
        request,
        chat_id=chat_id,
        name=chat.get("name") or "",
        members=members,
        admin_email=chat.get("admin"),
        is_group=_build_is_group(chat.get("name"), members),
        project_id=link["planka_project_id"] if link else None,
        board_id=link["planka_board_id"] if link else None,
    )

    await _upsert_link(
        conn,
        chat_id=chat_id,
        project_id=sync_result["projectId"],
        board_id=sync_result["boardId"],
        admin_email=chat.get("admin"),
    )

    return sync_result


@api_router.post("/chats/")
async def create_chat(
    request: CreateChatRequest,
    server_request: Request,
    response: Response,
    refresh_token: Optional[str] = Cookie(default=None),
    authorization: str = Header(),
) -> Dict[str, Any]:
    email = request.email.strip().lower()
    payload = request.payload.model_dump()
    payload_members = _normalize_members(payload.get("members", []))
    if email not in payload_members:
        payload_members = [email, *payload_members]

    db = server_request.app.state.db
    now = int(datetime.now(timezone.utc).timestamp()) * 1000
    chat_id = str(uuid.uuid4())

    token = await auth_middleware(email, response, refresh_token, authorization)

    try:
        async with db.transaction() as conn:
            await conn.execute(
                """
                INSERT INTO chats (id, name, description, avatar, admin, members, created_at, updated_at)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                """,
                chat_id,
                payload.get("name", ""),
                payload.get("description", ""),
                payload.get("avatar"),
                email,
                payload_members,
                now,
                now,
            )

            for member in payload_members:
                await conn.execute(
                    """
                    INSERT INTO unread_counts (chat_id, user_email, count)
                    VALUES ($1, $2, 0)
                    ON CONFLICT (chat_id, user_email) DO NOTHING
                    """,
                    chat_id,
                    member,
                )

            sync_result = await sync_chat_to_planka(
                server_request,
                chat_id=chat_id,
                name=payload.get("name", ""),
                members=payload_members,
                admin_email=email,
                is_group=_build_is_group(payload.get("name"), payload_members),
            )

            await _upsert_link(
                conn,
                chat_id=chat_id,
                project_id=sync_result["projectId"],
                board_id=sync_result["boardId"],
                admin_email=email,
            )

            chat_row = await conn.fetchrow("SELECT * FROM chats WHERE id = $1", chat_id)
            result_chat = await _build_chat_payload(conn, chat_row)
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error creating chat: {e}")
        raise HTTPException(status_code=500, detail="Server error")

    return {"chat": result_chat, "token": token}


@api_router.put("/chats/")
async def edit_chat(
    server_request: Request,
    response: Response,
    email: str = Form(...),
    chat_id: str = Form(...),
    payload: str = Form(...),
    avatar: Optional[UploadFile] = None,
    refresh_token: Optional[str] = Cookie(default=None),
    authorization: str = Header(),
) -> Dict[str, Any]:
    email = email.strip().lower()
    token = await auth_middleware(email, response, refresh_token, authorization)
    db = server_request.app.state.db
    removed_members: list[str] = []

    try:
        try:
            payload_dict = json.loads(payload)
        except json.JSONDecodeError:
            raise HTTPException(status_code=422, detail="Invalid payload JSON")

        payload_dict.pop("id", None)
        payload_dict.pop("updated_at", None)
        payload_dict.pop("_id", None)
        payload_dict.pop("unreadCounts", None)
        payload_dict.pop("lastUpdated", None)
        payload_dict.pop("last_updated_message_id", None)
        payload_dict.pop("created_at", None)
        payload_dict.pop("admin", None)
        allowed_update_fields = {"name", "description", "avatar", "members"}
        unknown_fields = [key for key in payload_dict.keys() if key not in allowed_update_fields]
        if unknown_fields:
            raise HTTPException(
                status_code=422,
                detail=f"Unsupported fields in payload: {', '.join(sorted(unknown_fields))}",
            )

        async with db.transaction() as conn:
            current_row = await conn.fetchrow("SELECT * FROM chats WHERE id = $1", chat_id)
            if not current_row:
                raise HTTPException(status_code=404, detail="Chat not found")
            if current_row["admin"] != email:
                raise HTTPException(status_code=403, detail="Only chat admin can edit this chat")

            if payload_dict.get("avatar") == "clear":
                payload_dict["avatar"] = None
            elif avatar:
                payload_dict["avatar"] = await server_request.app.state.cloud_api.save_chat_avatar(
                    chat_id, avatar
                )

            old_members = _normalize_members(current_row["members"] or [])
            if "members" in payload_dict:
                payload_dict["members"] = _normalize_members(payload_dict.get("members", []))
                if not payload_dict["members"]:
                    raise HTTPException(status_code=422, detail="Chat must have at least one member")

            now = int(datetime.now(timezone.utc).timestamp()) * 1000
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
            updated_row = await conn.fetchrow(query, *values)
            if not updated_row:
                raise HTTPException(status_code=404, detail="Chat not found")

            new_members = _normalize_members(updated_row["members"] or [])
            added_members = [m for m in new_members if m not in old_members]
            removed_members = [m for m in old_members if m not in new_members]

            for member in added_members:
                await conn.execute(
                    """
                    INSERT INTO unread_counts (chat_id, user_email, count)
                    VALUES ($1, $2, 0)
                    ON CONFLICT (chat_id, user_email) DO NOTHING
                    """,
                    chat_id,
                    member,
                )

            for member in removed_members:
                await conn.execute(
                    "DELETE FROM unread_counts WHERE chat_id = $1 AND user_email = $2",
                    chat_id,
                    member,
                )

            link_row = await conn.fetchrow(
                "SELECT planka_project_id, planka_board_id FROM chat_planka_links WHERE chat_id = $1",
                chat_id,
            )

            sync_result = await sync_chat_to_planka(
                server_request,
                chat_id=chat_id,
                name=updated_row["name"] or "",
                members=new_members,
                admin_email=updated_row["admin"],
                is_group=_build_is_group(updated_row["name"], new_members),
                project_id=link_row["planka_project_id"] if link_row else None,
                board_id=link_row["planka_board_id"] if link_row else None,
            )

            await _upsert_link(
                conn,
                chat_id=chat_id,
                project_id=sync_result["projectId"],
                board_id=sync_result["boardId"],
                admin_email=updated_row["admin"],
            )

            chat_data = await _build_chat_payload(conn, updated_row)
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error editing chat: {e}")
        raise HTTPException(status_code=500, detail="Server error")

    await _notify_chat_removed(chat_id, removed_members)
    return {"chat": chat_data, "token": token}


@api_router.post("/chats/{chat_id}/leave")
async def leave_chat(
    chat_id: str,
    request_data: LeaveChatRequest,
    request: Request,
    response: Response,
    refresh_token: Optional[str] = Cookie(default=None),
    authorization: str = Header(),
) -> Dict[str, Any]:
    email = request_data.email.strip().lower()
    token = await auth_middleware(email, response, refresh_token, authorization)
    db = request.app.state.db
    removed_members: list[str] = []
    deleted_chat = False

    try:
        async with db.transaction() as conn:
            chat_row = await conn.fetchrow("SELECT * FROM chats WHERE id = $1", chat_id)
            if not chat_row:
                raise HTTPException(status_code=404, detail="Chat not found")

            members = _normalize_members(chat_row["members"] or [])
            if email not in members:
                raise HTTPException(status_code=403, detail="User is not a chat member")

            new_members = [m for m in members if m != email]
            link_row = await conn.fetchrow(
                "SELECT planka_project_id, planka_board_id FROM chat_planka_links WHERE chat_id = $1",
                chat_id,
            )

            if not new_members:
                await delete_chat_from_planka(
                    request,
                    chat_id=chat_id,
                    project_id=link_row["planka_project_id"] if link_row else None,
                    board_id=link_row["planka_board_id"] if link_row else None,
                )
                await request.app.state.cloud_api.delete_chat_avatar(chat_id)
                await conn.execute("DELETE FROM chats WHERE id = $1", chat_id)
                deleted_chat = True
            else:
                next_admin = chat_row["admin"]
                if next_admin == email:
                    next_admin = new_members[0]

                now = int(datetime.now(timezone.utc).timestamp()) * 1000
                updated_row = await conn.fetchrow(
                    """
                    UPDATE chats
                    SET members = $1, admin = $2, updated_at = $3
                    WHERE id = $4
                    RETURNING *
                    """,
                    new_members,
                    next_admin,
                    now,
                    chat_id,
                )

                await conn.execute(
                    "DELETE FROM unread_counts WHERE chat_id = $1 AND user_email = $2",
                    chat_id,
                    email,
                )

                for member in new_members:
                    await conn.execute(
                        """
                        INSERT INTO unread_counts (chat_id, user_email, count)
                        VALUES ($1, $2, 0)
                        ON CONFLICT (chat_id, user_email) DO NOTHING
                        """,
                        chat_id,
                        member,
                    )

                sync_result = await sync_chat_to_planka(
                    request,
                    chat_id=chat_id,
                    name=updated_row["name"] or "",
                    members=new_members,
                    admin_email=next_admin,
                    is_group=_build_is_group(updated_row["name"], new_members),
                    project_id=link_row["planka_project_id"] if link_row else None,
                    board_id=link_row["planka_board_id"] if link_row else None,
                )

                await _upsert_link(
                    conn,
                    chat_id=chat_id,
                    project_id=sync_result["projectId"],
                    board_id=sync_result["boardId"],
                    admin_email=next_admin,
                )

                chat_data = await _build_chat_payload(conn, updated_row)
                removed_members = [email]
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error leaving chat: {e}")
        raise HTTPException(status_code=500, detail="Server error")

    if deleted_chat:
        return {"id": chat_id, "deleted": True, "token": token}
    await _notify_chat_removed(chat_id, removed_members)
    return {"chat": chat_data, "deleted": False, "token": token}


@api_router.delete("/chats/{email}/{chat_id}")
async def delete_chat(
    email: str,
    chat_id: str,
    request: Request,
    response: Response,
    refresh_token: Optional[str] = Cookie(default=None),
    authorization: str = Header(),
) -> Dict[str, Any]:
    email = email.strip().lower()
    token = await auth_middleware(email, response, refresh_token, authorization)
    db = request.app.state.db

    try:
        async with db.transaction() as conn:
            chat_row = await conn.fetchrow("SELECT admin FROM chats WHERE id = $1", chat_id)
            if not chat_row:
                raise HTTPException(status_code=404, detail="Chat not found")
            if chat_row["admin"] != email:
                raise HTTPException(status_code=403, detail="Only chat admin can delete this chat")

            link_row = await conn.fetchrow(
                "SELECT planka_project_id, planka_board_id FROM chat_planka_links WHERE chat_id = $1",
                chat_id,
            )

            await delete_chat_from_planka(
                request,
                chat_id=chat_id,
                project_id=link_row["planka_project_id"] if link_row else None,
                board_id=link_row["planka_board_id"] if link_row else None,
            )

            await request.app.state.cloud_api.delete_chat_avatar(chat_id)
            deleted = await conn.fetchrow("DELETE FROM chats WHERE id = $1 RETURNING id", chat_id)
            if not deleted:
                raise HTTPException(status_code=404, detail="Chat not found")
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error deleting chat: {e}")
        raise HTTPException(status_code=500, detail="Server error")

    try:
        tasks_api_url = (getattr(request.app.state, "tasks_api_url", "") or "").strip()
        if tasks_api_url:
            parsed = urlparse(tasks_api_url)
            if not parsed.scheme:
                tasks_api_url = f"http://{tasks_api_url}"
            async with httpx.AsyncClient() as client:
                await client.delete(f"{tasks_api_url.rstrip('/')}/tasks/{chat_id}")
    except (httpx.RequestError, ValueError):
        pass

    return {"id": chat_id, "token": token}


@api_router.post("/internal/planka/resync-members")
async def resync_planka_by_members(
    request: Request,
    payload: Dict[str, Any],
    x_chat_internal_token: Optional[str] = Header(None),
):
    expected = request.app.state.chat_internal_token
    if not expected or x_chat_internal_token != expected:
        raise HTTPException(status_code=401, detail="Unauthorized")

    raw_emails = payload.get("emails") if isinstance(payload, dict) else None
    if not isinstance(raw_emails, list):
        raise HTTPException(status_code=422, detail="emails must be an array")

    target_emails = _normalize_members(raw_emails)
    if not target_emails:
        return {"total": 0, "synced": 0, "failed": 0, "errors": []}

    db = request.app.state.db
    chats_rows = await db.fetch(
        "SELECT * FROM chats WHERE members && $1::text[] ORDER BY updated_at DESC",
        target_emails,
    )

    synced = 0
    failed = 0
    errors = []

    for row in chats_rows:
        chat = transform_postgres_record(row)
        chat_id = chat["id"]
        link = await db.fetchrow(
            "SELECT planka_project_id, planka_board_id FROM chat_planka_links WHERE chat_id = $1",
            chat_id,
        )

        try:
            async with db.transaction() as conn:
                await _sync_single_chat_with_planka(conn, request, chat, link)
            synced += 1
        except Exception as e:
            failed += 1
            errors.append({"chat_id": chat_id, "error": str(e)})

    return {"total": len(chats_rows), "synced": synced, "failed": failed, "errors": errors[:50]}


@api_router.post("/internal/planka/backfill")
async def backfill_planka_links(request: Request, x_chat_internal_token: Optional[str] = Header(None)):
    expected = request.app.state.chat_internal_token
    if not expected or x_chat_internal_token != expected:
        raise HTTPException(status_code=401, detail="Unauthorized")

    db = request.app.state.db
    synced = 0
    failed = 0
    errors = []

    chats_rows = await db.fetch("SELECT * FROM chats ORDER BY created_at ASC")
    for row in chats_rows:
        chat = transform_postgres_record(row)
        chat_id = chat["id"]
        members = _normalize_members(chat.get("members", []))
        if not members:
            continue

        link = await db.fetchrow(
            "SELECT planka_project_id, planka_board_id FROM chat_planka_links WHERE chat_id = $1",
            chat_id,
        )

        try:
            async with db.transaction() as conn:
                await _sync_single_chat_with_planka(conn, request, chat, link)
            synced += 1
        except Exception as e:
            failed += 1
            errors.append({"chat_id": chat_id, "error": str(e)})

    return {"total": len(chats_rows), "synced": synced, "failed": failed, "errors": errors[:50]}
