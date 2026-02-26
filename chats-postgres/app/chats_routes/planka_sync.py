import httpx
from fastapi import HTTPException, Request, status
from typing import Optional


def _build_timeout(request: Request) -> httpx.Timeout:
    timeout_ms = getattr(request.app.state, "planka_sync_timeout_ms", 10000)
    seconds = max(timeout_ms / 1000, 1)
    return httpx.Timeout(seconds)


def _build_headers(request: Request) -> dict:
    token = getattr(request.app.state, "planka_internal_token", "")
    if not token:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Planka internal token is not configured",
        )
    return {"Authorization": f"Bearer {token}"}


async def sync_chat_to_planka(
    request: Request,
    *,
    chat_id: str,
    name: str,
    members: list[str],
    admin_email: Optional[str],
    is_group: bool,
    project_id: Optional[str] = None,
    board_id: Optional[str] = None,
) -> dict:
    base_url = getattr(request.app.state, "planka_internal_url", "").rstrip("/")
    if not base_url:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Planka internal URL is not configured",
        )

    payload = {
        "chatId": chat_id,
        "name": name or "",
        "members": members,
        "adminEmail": admin_email,
        "isGroup": bool(is_group),
        "projectId": project_id,
        "boardId": board_id,
    }

    try:
        async with httpx.AsyncClient(timeout=_build_timeout(request)) as client:
            resp = await client.post(
                f"{base_url}/api/_internal/chat-projects/sync",
                json=payload,
                headers=_build_headers(request),
            )
    except httpx.RequestError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Planka sync request failed: {exc}",
        )

    if resp.status_code >= 400:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Planka sync failed ({resp.status_code}): {resp.text}",
        )

    data = resp.json()
    item = data.get("item") if isinstance(data, dict) else None
    if not isinstance(item, dict):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Planka sync returned invalid payload",
        )

    return item


async def delete_chat_from_planka(
    request: Request,
    *,
    chat_id: str,
    project_id: Optional[str] = None,
    board_id: Optional[str] = None,
) -> None:
    base_url = getattr(request.app.state, "planka_internal_url", "").rstrip("/")
    if not base_url:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Planka internal URL is not configured",
        )

    payload = {
        "chatId": chat_id,
        "projectId": project_id,
        "boardId": board_id,
    }

    try:
        async with httpx.AsyncClient(timeout=_build_timeout(request)) as client:
            resp = await client.post(
                f"{base_url}/api/_internal/chat-projects/delete",
                json=payload,
                headers=_build_headers(request),
            )
    except httpx.RequestError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Planka delete request failed: {exc}",
        )

    if resp.status_code >= 400:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Planka delete failed ({resp.status_code}): {resp.text}",
        )
