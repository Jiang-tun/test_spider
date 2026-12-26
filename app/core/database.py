"""数据库引擎与 Session 管理."""

from __future__ import annotations

from collections.abc import Generator
from typing import Any

from sqlmodel import Session, SQLModel, create_engine

from app.core.config import settings

# SQLite（测试场景）不支持连接池参数，需要单独处理
_db_uri = str(settings.DATABASE_URI)
_engine_kwargs: dict[str, Any] = {
    "echo": settings.SQL_ECHO,
    "pool_pre_ping": True,
}
if _db_uri.startswith("sqlite"):
    _engine_kwargs["connect_args"] = {"check_same_thread": False}
else:
    _engine_kwargs["pool_size"] = settings.DB_POOL_SIZE
    _engine_kwargs["max_overflow"] = settings.DB_MAX_OVERFLOW
    # MySQL 长连接回收，避免 wait_timeout 踢出导致的 2006 错误
    _engine_kwargs["pool_recycle"] = 3600
    # MySQL/PostgreSQL 事务隔离级别，避免脏读
    _engine_kwargs["isolation_level"] = "REPEATABLE READ"
    # 连接超时：数据库未就绪时快速失败，供启动探测降级
    _engine_kwargs["connect_args"] = {"connect_timeout": 3}

engine = create_engine(_db_uri, **_engine_kwargs)


def init_db() -> None:
    """初始化数据库，创建所有表.

    生产环境请使用 alembic 迁移，此处仅用于本地 / 测试快速建表.
    """
    # 导入 models 以便 SQLModel.metadata 能够注册所有表
    from app import models  # noqa: F401

    SQLModel.metadata.create_all(engine)


def get_session() -> Generator[Session, None, None]:
    """FastAPI 依赖：获取数据库会话.

    使用 yield 语法保证异常时 Session 正常关闭.
    """
    with Session(engine) as session:
        yield session
