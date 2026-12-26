"""健康检查端点."""

from __future__ import annotations

from fastapi import APIRouter
from sqlalchemy import text
from sqlmodel import Session

from app.core.config import settings
from app.core.database import engine

router = APIRouter()


def _database_status() -> str:
    """探测数据库连通性，返回 up / down."""
    try:
        with Session(engine) as session:
            session.execute(text("SELECT 1"))
        return "up"
    except Exception:  # pylint: disable=broad-except
        return "down"


@router.get("", summary="健康检查")
def health() -> dict:
    """健康检查：应用状态 + 数据库连通状态."""
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "env": settings.APP_ENV,
        "database": _database_status(),
    }
