"""API dependencies: authentication and admin guard (§18.1)."""

from __future__ import annotations

from fastapi import Depends, Header, HTTPException, Request

from dualis.config.settings import Settings, get_settings


def _extract_bearer(authorization: str | None) -> str | None:
    if not authorization or not authorization.lower().startswith("bearer "):
        return None
    return authorization.split(" ", 1)[1].strip()


async def current_user(
    request: Request,
    authorization: str | None = Header(default=None),
    settings: Settings = Depends(get_settings),
) -> str:
    """Return the caller id; enforce bearer auth when configured."""
    token = _extract_bearer(authorization)
    if settings.auth_token:
        if token != settings.auth_token:
            raise HTTPException(status_code=401, detail="unauthorized")
        return "authenticated"
    return token or "anonymous"


async def require_admin(
    request: Request,
    authorization: str | None = Header(default=None),
    settings: Settings = Depends(get_settings),
) -> str:
    token = _extract_bearer(authorization)
    if settings.admin_token:
        if token != settings.admin_token:
            raise HTTPException(status_code=403, detail="admin required")
        return "admin"
    raise HTTPException(status_code=403, detail="admin not configured")
