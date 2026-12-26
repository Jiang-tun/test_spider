"""FastAPI 应用入口."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi_pagination import add_pagination
from loguru import logger
from sqlalchemy import text

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.database import engine
from app.core.exceptions import register_exception_handlers
from app.core.logging import setup_logging
from app.core.middleware import TraceIDMiddleware


def _probe_database() -> None:
    """启动时探测数据库连通性（带超时），缺席降级不阻塞启动."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        logger.info("数据库连接正常: {}", settings.DATABASE_URI)
    except Exception as exc:  # pylint: disable=broad-except
        logger.warning("数据库未就绪，数据接口将返回 500，请配置 .env: {}", exc)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """应用生命周期.

    - 启动：初始化日志、探测数据库
    - 关闭：优雅释放资源
    """
    setup_logging()
    logger.info("{} starting | env={} | debug={}", settings.APP_NAME, settings.APP_ENV, settings.DEBUG)
    _probe_database()

    yield

    logger.info("{} stopped", settings.APP_NAME)


def create_app() -> FastAPI:
    """工厂函数：创建 FastAPI 应用实例."""
    if settings.DEBUG:
        # DEBUG 模式下打印全部配置，便于本地排查；生产环境（DEBUG=false）不输出，避免泄露敏感配置
        logger.debug("settings: {}", settings)

    app_ = FastAPI(
        title=settings.APP_NAME,
        # 注意：固定 False。DEBUG 环境变量仅控制日志级别与 SQL echo；
        # 若传 True，Starlette 会绕过统一异常处理器返回原始堆栈，违反统一响应规范
        debug=False,
        version="0.1.0",
        openapi_url=f"{settings.API_V1_PREFIX}/openapi.json",
        docs_url=f"{settings.API_V1_PREFIX}/docs",
        redoc_url=f"{settings.API_V1_PREFIX}/redoc",
        lifespan=lifespan,
    )

    app_.add_middleware(
        CORSMiddleware,
        allow_origins=settings.ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 注意：TraceID 中间件需在 CORS 之后添加，以保证其处于最外层（Starlette 中间件后注册先执行），
    # 从而为所有后续逻辑提供 trace_id 上下文
    app_.add_middleware(TraceIDMiddleware)

    register_exception_handlers(app_)
    app_.include_router(api_router, prefix=settings.API_V1_PREFIX)

    # 添加分页插件
    add_pagination(app_)

    return app_


app = create_app()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
    )
