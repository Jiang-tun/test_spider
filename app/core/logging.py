"""日志配置 - 基于 loguru."""

from __future__ import annotations

import functools
import inspect
import logging
import sys
from collections.abc import Callable
from typing import Any

from loguru import logger

from app.core.config import settings
from app.core.context_var import get_trace_id, trace_id_var


def with_trace(func: Callable[..., Any]) -> Callable[..., Any]:
    """包装函数，在执行时把当前请求的 trace_id 透传到上下文与日志.

    用于 ``BackgroundTasks.add_task`` 等"脱离请求生命周期"的场景：
    在调用 ``with_trace`` 的瞬间（仍处于请求上下文）抓取 trace_id，
    在被包装函数真正执行时再写回 ``ContextVar`` 与 loguru extra。

    :param func: 待包装的同步或异步函数
    :return: 包装后的函数，签名与原函数一致
    """
    trace_id = get_trace_id() or "-"

    if inspect.iscoroutinefunction(func):
        @functools.wraps(func)
        async def _async_wrapper(*args: Any, **kwargs: Any) -> Any:
            token = trace_id_var.set(trace_id)
            try:
                with logger.contextualize(trace_id=trace_id):
                    return await func(*args, **kwargs)
            finally:
                trace_id_var.reset(token)

        return _async_wrapper

    @functools.wraps(func)
    def _sync_wrapper(*args: Any, **kwargs: Any) -> Any:
        token = trace_id_var.set(trace_id)
        try:
            with logger.contextualize(trace_id=trace_id):
                return func(*args, **kwargs)
        finally:
            trace_id_var.reset(token)

    return _sync_wrapper


class InterceptHandler(logging.Handler):
    """拦截标准 logging 输出，统一转发到 loguru."""

    def emit(self, record: logging.LogRecord) -> None:
        """重写 emit 方法."""
        try:
            level: str | int = logger.level(record.levelname).name
        except ValueError:
            level = record.levelno

        # 读取当前请求上下文的 trace_id；logger.patch 中创建的 logger 实例不会自动继承
        # contextualize 注入的 extra，需在 patch 回调里显式写入 record.extra。
        trace_id = get_trace_id() or "-"

        # 直接使用 record 自带的源信息（name/funcName/lineno），通过 logger.patch
        # 强制覆盖 loguru 推断出的调用位置。这样无论标准 logging 内部经过多少层
        # 调用（callHandlers/handle/emit 等），都能准确定位到真正的业务调用方。
        def _patcher(r: dict) -> None:
            r["name"] = record.name
            r["function"] = record.funcName
            r["line"] = record.lineno
            r["extra"]["trace_id"] = trace_id

        patched = logger.patch(_patcher)  # type: ignore
        patched.opt(depth=0, exception=record.exc_info).log(
            level,
            record.getMessage(),
        )


def setup_logging() -> None:
    """初始化全局日志."""
    # 移除默认 handler
    logger.remove()

    # 为 extra 字段提供默认值，避免在无请求上下文（启动 / 后台任务）时格式化报错
    logger.configure(extra={"trace_id": "-"})

    log_format = (
        "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
        "<level>{level: <8}</level> | "
        "<cyan>{extra[trace_id]}</cyan> | "
        "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
        "<level>{message}</level>"
    )

    # 控制台输出
    logger.add(
        sys.stdout,
        format=log_format,
        level="DEBUG" if settings.DEBUG else "INFO",
        colorize=True,
        backtrace=True,
        diagnose=settings.DEBUG,
    )

    # 拦截第三方库的标准 logging
    # 1. 替换 root logger 的 handler，确保所有未单独配置的 logger 都走 InterceptHandler
    logging.basicConfig(handlers=[InterceptHandler()], level=0, force=True)

    # 2. 清理所有已存在的 logger 的 handler，并启用 propagate，避免重复输出
    #    （特别是 SQLAlchemy 在 echo=True 时会给 sqlalchemy.engine.Engine 单独添加 handler）
    for logger_name in list(logging.root.manager.loggerDict.keys()):
        existing_logger = logging.getLogger(logger_name)
        existing_logger.handlers = []
        existing_logger.propagate = True

    # 3. 显式为关注的第三方库 logger 设置级别（确保不会被各自默认级别屏蔽）
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access", "fastapi", "sqlalchemy.engine"):
        logging_logger = logging.getLogger(name)
        logging_logger.handlers = []
        logging_logger.propagate = True
