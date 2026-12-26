"""Item 模型（demo 业务域，可替换为实际业务模型）."""

from __future__ import annotations

from sqlmodel import Field

from app.models.base import IDMixin, TimestampMixin


class ItemBase(TimestampMixin):
    """Item 公共字段."""

    title: str = Field(max_length=128, description="标题")
    description: str = Field(default="", max_length=2000, description="描述")
    price: float = Field(default=0, description="价格")
    is_active: bool = Field(default=True, description="是否上架")


class Item(IDMixin, ItemBase, table=True):
    """Item 表 ORM 模型."""

    __tablename__ = "t_item"
