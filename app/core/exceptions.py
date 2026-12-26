"""自定义异常与全局异常处理器.

使用示例::

    from app.core.exceptions import NotFoundError, AppException

    # 1. 使用预定义异常
    if user is None:
        raise NotFoundError(message="用户不存在")

    # 2. 自定义业务异常（自定义业务码）
    raise AppExceptionError(
        message="余额不足",
        code=10001,
        status_code=400,
    )

返回体统一格式::

    {"code": 10001, "message": "余额不足", "data": null}
"""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from loguru import logger
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.context_var import get_trace_id
from app.core.middleware import TRACE_ID_HEADER


class AppExceptionError(Exception):
    """业务异常基类.

    用于区分业务异常与系统异常. 所有业务异常统一继承此类.
    """

    status_code: int = status.HTTP_400_BAD_REQUEST
    code: int = 1
    message: str = "业务异常"

    def __init__(
        self,
        message: str | None = None,
        *,
        code: int | None = None,
        status_code: int | None = None,
        data: Any = None,
    ) -> None:
        """构造业务异常.

        :param message: 异常信息
        :param code: 业务状态码
        :param status_code: HTTP 状态码
        :param data: 附加数据
        """
        if message is not None:
            self.message = message
        if code is not None:
            self.code = code
        if status_code is not None:
            self.status_code = status_code
        self.data = data
        super().__init__(self.message)


class NotFoundError(AppExceptionError):
    """资源不存在."""

    status_code = status.HTTP_404_NOT_FOUND
    code = 40400
    message = "资源不存在"


class UnauthorizedError(AppExceptionError):
    """未认证."""

    status_code = status.HTTP_401_UNAUTHORIZED
    code = 40100
    message = "未认证或凭证已失效"


class ForbiddenError(AppExceptionError):
    """无权限."""

    status_code = status.HTTP_403_FORBIDDEN
    code = 40300
    message = "无访问权限"


class ConflictError(AppExceptionError):
    """资源冲突."""

    status_code = status.HTTP_409_CONFLICT
    code = 40900
    message = "资源冲突"


def _make_response(
    *,
    status_code: int,
    code: int,
    message: str,
    data: Any = None,
) -> JSONResponse:
    """统一的错误返回体."""
    trace_id = get_trace_id()
    content: dict[str, Any] = {
        "code": code,
        "message": message,
        "data": data,
        "trace_id": trace_id or None,
    }
    headers = {TRACE_ID_HEADER: trace_id} if trace_id else None
    return JSONResponse(
        status_code=status_code,
        content=jsonable_encoder(content),
        headers=headers,
    )


def register_exception_handlers(app: FastAPI) -> None:
    """注册全局异常处理器.

    :param app: FastAPI 应用实例
    """

    @app.exception_handler(AppExceptionError)
    async def handle_app_exception(_: Request, exc: AppExceptionError) -> JSONResponse:
        logger.warning("AppException: code={} message={}", exc.code, exc.message)
        return _make_response(
            status_code=exc.status_code,
            code=exc.code,
            message=exc.message,
            data=exc.data,
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        _: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        logger.warning("Validation error: {}", exc.errors())
        return _make_response(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            code=42200,
            message="参数校验失败",
            data=exc.errors(),
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(
        _: Request,
        exc: StarletteHTTPException,
    ) -> JSONResponse:
        return _make_response(
            status_code=exc.status_code,
            code=exc.status_code * 100,
            message=str(exc.detail),
        )

    @app.exception_handler(Exception)
    async def handle_unknown_exception(_: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled exception: {}", exc)
        return _make_response(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            code=50000,
            message="服务器内部错误",
        )
