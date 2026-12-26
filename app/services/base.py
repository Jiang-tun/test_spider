from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from fastapi_filter.contrib.sqlalchemy import Filter
from pydantic import BaseModel
from sqlmodel import Session

from app.core.exceptions import NotFoundError
from app.crud.base import CRUDBase
from app.schemas.common import PageResponse


class ServiceBase[CRUDType: CRUDBase]:
    """Service 基类：业务逻辑层，封装对 CRUD 的调用.

    方法返回值使用 Any 标注：具体模型类型由子类按业务模型收窄，
    避免方法级泛型 TypeVar 无法从入参推断导致的静态检查噪音。
    """

    def __init__(self, db: Session, crud: CRUDType):
        self.db = db
        self.crud = crud

    def create(self, obj_in: BaseModel | dict[str, Any]) -> Any:
        """创建."""
        return self.crud.create(self.db, obj_in=obj_in)

    def create_multi(self, objs_in: list[BaseModel | dict[str, Any]]) -> list[Any]:
        """批量创建."""
        return self.crud.create_multi(self.db, objs_in=objs_in)

    def create_or_update(
        self,
        obj_in: BaseModel | dict[str, Any],
        unique_fields: str | Sequence[str] | None = None,
    ) -> Any:
        """根据唯一字段创建或更新."""
        return self.crud.create_or_update(
            self.db,
            obj_in=obj_in,
            unique_fields=unique_fields,
        )

    def create_or_update_multi(
        self,
        objs_in: list[BaseModel | dict[str, Any]],
        unique_fields: str | Sequence[str] | None = None,
    ) -> list[Any]:
        """批量根据唯一字段创建或更新."""
        return self.crud.create_or_update_multi(
            self.db,
            objs_in=objs_in,
            unique_fields=unique_fields,
        )

    def update(self, obj_id: int, obj_in: BaseModel | dict[str, Any]) -> Any:
        """更新."""
        db_obj = self.crud.get(self.db, obj_id)
        if db_obj is None:
            raise NotFoundError(message="待更新的数据不存在")
        return self.crud.update(self.db, db_obj=db_obj, obj_in=obj_in)

    def get(self, obj_id: int) -> Any:
        """获取单个."""
        return self.crud.get_or_404(self.db, obj_id=obj_id)

    def delete(self, obj_id: int) -> Any:
        """删除."""
        return self.crud.remove(self.db, obj_id=obj_id)

    def list_objs(self, filter_params: Filter | None = None) -> Sequence[Any]:
        """获取过滤列表."""
        return self.crud.get_multi(self.db, filter_params=filter_params)

    def list_page_objs(self, filter_params: Filter | None = None) -> PageResponse[Any]:
        """分页获取过滤列表."""
        return self.crud.get_page_multi(self.db, filter_params=filter_params)
