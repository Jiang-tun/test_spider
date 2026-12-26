"""通用 Schema - 分页、统一响应."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, Self

from fastapi import Query
from fastapi_pagination import Params
from fastapi_pagination.bases import AbstractPage, AbstractParams
from pydantic import BaseModel, model_validator

from app.core.context_var import get_trace_id


class Response[T](BaseModel):
    """统一响应结构.

    所有接口统一返回该结构，包含业务状态码、消息、数据三个字段：

    :param code: 业务状态码，0 表示成功，其他值表示业务异常
    :param message: 描述信息
    :param data: 业务数据载荷
    :param trace_id: 调用链 ID，未显式指定时会自动从请求上下文注入
    """

    code: int = 0
    message: str | None = "ok"
    data: T | None = None
    trace_id: str | None = None

    @model_validator(mode="after")
    def _inject_trace_id(self) -> Self:
        """构造完成后自动注入当前请求上下文中的 trace_id（若未显式提供）."""
        if self.trace_id is None:
            self.trace_id = get_trace_id()
        return self


class PageParams(Params):
    """分页查询参数."""

    page: int = Query(1, ge=1, description="页码")
    size: int = Query(10, ge=1, le=1000, alias="page_size", description="每页条数")


class PageResult[T](BaseModel):
    """分页返回结构."""

    total: int
    page: int
    page_size: int
    content: Sequence[T]


class PageResponse[T](Response[PageResult[T]], AbstractPage[T]):
    """统一分页响应结构."""

    __params_type__ = PageParams

    @classmethod
    def create(
        cls,
        items: Sequence[T],
        params: AbstractParams,
        *,
        total: int | None = None,
        **kwargs: Any,
    ) -> Self:
        if not isinstance(params, PageParams):
            raise TypeError(f"params must be an instance of PageParams, got {type(params).__name__}")
        if total is None:
            raise ValueError("total is required for PageResponse.create")
        return cls(
            data=PageResult(
                total=total,
                page=params.page,
                page_size=params.size,
                content=items,
            )
        )
