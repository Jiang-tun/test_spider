"""SQLModel 数据库模型."""

from __future__ import annotations

from app.models.item import Item
from app.models.product import Product

# 新增表一定要在这里添加
__all__ = [
    "Item",
    "Product",
]
