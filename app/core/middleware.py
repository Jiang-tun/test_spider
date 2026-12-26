"""请求级中间件 - 注入 trace_id 与请求耗时日志."""

from __future__ import annotations

import uuid

from fastapi import Request, Response
from loguru import logger
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

from app.core.context_var import trace_id_var

TRACE_ID_HEADER = "X-Trace-ID"


class TraceIDMiddleware(BaseHTTPMiddleware):
    """注入 trace_id 并记录请求耗时.

    - 优先复用上游传入的 ``X-Trace-ID``，否则自动生成 UUID4
    - 写入 ``ContextVar`` 与 ``loguru.contextualize``，使日志自动携带 trace_id
    - 响应头回写 ``X-Trace-ID``，便于前端/网关链路追踪
    - 不捕获业务异常，统一交由全局 exception handler 处理
    """

    async def dispatch(
        self,
        request: Request,
        call_next: RequestResponseEndpoint,
    ) -> Response:
        trace_id = request.headers.get(TRACE_ID_HEADER) or uuid.uuid4().hex[:16]
        token = trace_id_var.set(trace_id)
        try:
            with logger.contextualize(trace_id=trace_id):
                logger.info("{method} {path}", method=request.method, path=request.url.path)
                response = await call_next(request)
                response.headers[TRACE_ID_HEADER] = trace_id
                return response
        finally:
            trace_id_var.reset(token)
