"""API 全局依赖."""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request
from loguru import logger
from sqlmodel import Session

from app.core.config import settings
from app.core.database import get_session
from app.core.exceptions import UnauthorizedError


def get_current_user(request: Request) -> str:
    """获取当前登录用户（认证占位）.

    非生产环境直接返回 settings.MOCK_USER，便于本地开发与测试；
    生产环境抛出 UnauthorizedError。接入真实认证时在此处替换实现，
    参考：从请求头解析 token -> 校验 -> 返回用户标识。

    :raises UnauthorizedError: 生产环境下未接入认证
    """
    _ = request.headers  # 接入真实认证时从 headers 解析凭证
    if not settings.is_production:
        return settings.MOCK_USER
    logger.warning("生产环境尚未接入认证实现，拒绝访问")
    raise UnauthorizedError("Invalid Auth")


CurrentUser = Annotated[str, Depends(get_current_user)]
DBSession = Annotated[Session, Depends(get_session)]
