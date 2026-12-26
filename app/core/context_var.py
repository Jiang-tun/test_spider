"""请求级上下文变量."""

from __future__ import annotations

from contextvars import ContextVar

# 请求级 trace_id 上下文变量，供日志、异常处理器、业务代码共享读取
trace_id_var: ContextVar[str] = ContextVar("trace_id")


def get_trace_id() -> str:
    """获取当前请求的 trace_id，无请求上下文时返回空串."""
    return trace_id_var.get("")
