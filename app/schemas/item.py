"""Item Schema：入参 / 出参 / 过滤器."""

from __future__ import annotations

from fastapi_filter.contrib.sqlalchemy import Filter
from pydantic import Field

from app.models.item import Item, ItemBase


class ItemCreate(ItemBase):
    """创建 Item 入参."""


class ItemUpdate(ItemBase):
    """更新 Item 入参（exclude_unset 语义下仅更新显式传入的字段）."""


class ItemRead(ItemBase):
    """Item 返回结构."""

    id: int


class ItemFilter(Filter):
    """Item 搜索查询."""

    title__ilike: str | None = Field(default=None, alias="title", description="标题模糊查询")
    is_active: bool | None = Field(default=None, description="按上架状态过滤")
    price__gte: float | None = Field(default=None, alias="price_min", description="最低价格")
    price__lte: float | None = Field(default=None, alias="price_max", description="最高价格")
    order_by: list[str] = Field(default=["-id"], description="排序字段")

    class Constants(Filter.Constants):
        model = Item
