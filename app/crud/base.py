"""CRUD 泛型基类."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, cast

from fastapi_filter.contrib.sqlalchemy import Filter
from fastapi_pagination.ext.sqlmodel import paginate
from pydantic import BaseModel
from sqlmodel import Session, SQLModel, func, inspect, select
from sqlmodel.sql.expression import Select, SelectOfScalar

from app.core.exceptions import NotFoundError
from app.schemas.common import PageResponse


class CRUDBase[ModelType: SQLModel]:
    """CRUD 基类，提供通用的增删改查方法.

    所有子类只需传入对应的 SQLModel 类，即可获得基础能力.
    复杂的查询逻辑请在子类中扩展.
    """

    def __init__(self, model: type[ModelType]) -> None:
        """初始化.

        :param model: SQLModel 实体类
        """
        self.model = model

    def get(self, db: Session, obj_id: Any) -> ModelType | None:
        """按主键查询单个对象."""
        return db.get(self.model, obj_id)

    def get_or_404(self, db: Session, obj_id: Any) -> ModelType:
        """按主键查询单个对象，若不存在则抛出 404 异常."""
        obj = self.get(db, obj_id)
        if not obj:
            raise NotFoundError()
        return obj

    def get_by_field(self, db: Session, field: str, value: Any) -> ModelType | None:
        """按字段查询单个对象."""
        if not hasattr(self.model, field):
            raise ValueError(f"{self.model.__name__} 不存在字段 {field}")
        statement = select(self.model).where(getattr(self.model, field) == value)
        return db.exec(statement).first()

    def get_page_multi(
        self,
        db: Session,
        *,
        filter_params: Filter | None = None,
    ) -> PageResponse[Any]:
        """分页查询列表."""
        statement = select(self.model)
        if filter_params is not None:
            statement = filter_params.sort(filter_params.filter(statement))
        return paginate(db, statement)  # type: ignore[arg-type]

    def get_multi(
        self,
        db: Session,
        *,
        filter_params: Filter | None = None,
    ) -> Sequence[ModelType]:
        """查询列表."""
        statement = select(self.model)
        if filter_params is not None:
            statement = filter_params.sort(filter_params.filter(statement))
        return db.exec(statement).all()

    def count(self, db: Session, query: Select | SelectOfScalar | None = None) -> int:
        """返回记录总数."""
        if query is not None:
            statement = query.with_only_columns(func.count()).select_from(self.model).order_by(None).offset(None).limit(None)
        else:
            statement = select(func.count()).select_from(self.model)
        return db.exec(cast(SelectOfScalar, statement)).one()

    def create(self, db: Session, *, obj_in: BaseModel | dict[str, Any]) -> ModelType:
        """创建记录."""
        data = obj_in if isinstance(obj_in, dict) else obj_in.model_dump()
        db_obj = self.model(**data)
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def create_multi(self, db: Session, *, objs_in: list[BaseModel | dict[str, Any]]) -> list[ModelType]:
        """批量创建记录."""
        items = [obj_in if isinstance(obj_in, dict) else obj_in.model_dump() for obj_in in objs_in]
        db_objs = [self.model(**item) for item in items]
        db.add_all(db_objs)
        db.commit()
        for db_obj in db_objs:
            db.refresh(db_obj)
        return db_objs

    def update(
        self,
        db: Session,
        *,
        db_obj: ModelType,
        obj_in: BaseModel | dict[str, Any],
    ) -> ModelType:
        """更新记录."""
        update_data = obj_in if isinstance(obj_in, dict) else obj_in.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_obj, field, value)
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def _get_by_unique_fields(
        self,
        db: Session,
        data: dict[str, Any],
        unique_fields: Sequence[str],
    ) -> ModelType | None:
        """按指定的唯一字段组合查询单个对象."""
        if not unique_fields:
            raise ValueError("unique_fields 不能为空")
        statement = select(self.model)
        for field in unique_fields:
            if not hasattr(self.model, field):
                raise ValueError(f"{self.model.__name__} 不存在字段 {field}")
            if field not in data:
                raise ValueError(f"obj_in 中缺少唯一字段 {field}")
            statement = statement.where(getattr(self.model, field) == data[field])
        return db.exec(statement).first()

    def _resolve_unique_fields(
        self,
        unique_fields: str | Sequence[str] | None,
    ) -> list[str]:
        """规范化 unique_fields 参数，未指定时使用模型主键."""
        if unique_fields is None:
            primary_keys = cast(Sequence[Any], inspect(self.model).primary_key)  # type: ignore[union-attr]
            return [pk.name for pk in primary_keys]
        if isinstance(unique_fields, str):
            return [unique_fields]
        return list(unique_fields)

    def create_or_update(
        self,
        db: Session,
        *,
        obj_in: BaseModel | dict[str, Any],
        unique_fields: str | Sequence[str] | None = None,
    ) -> ModelType:
        """根据唯一字段创建或更新记录.

        :param db: 数据库会话
        :param obj_in: 入参，BaseModel 或 dict
        :param unique_fields: 唯一字段名或字段名列表，未指定时使用模型主键
        :return: 创建或更新后的模型实例
        """
        fields = self._resolve_unique_fields(unique_fields)
        data = obj_in if isinstance(obj_in, dict) else obj_in.model_dump()
        db_obj = self._get_by_unique_fields(db, data, fields)
        if db_obj is None:
            db_obj = self.model(**data)
            db.add(db_obj)
        else:
            for field, value in data.items():
                setattr(db_obj, field, value)
            db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def create_or_update_multi(
        self,
        db: Session,
        *,
        objs_in: list[BaseModel | dict[str, Any]],
        unique_fields: str | Sequence[str] | None = None,
    ) -> list[ModelType]:
        """批量根据唯一字段创建或更新记录.

        在同一事务中提交，减少数据库往返.

        :param db: 数据库会话
        :param objs_in: 入参列表，BaseModel 或 dict
        :param unique_fields: 唯一字段名或字段名列表，未指定时使用模型主键
        :return: 创建或更新后的模型实例列表
        """
        fields = self._resolve_unique_fields(unique_fields)
        db_objs: list[ModelType] = []
        for obj_in in objs_in:
            data = obj_in if isinstance(obj_in, dict) else obj_in.model_dump()
            db_obj = self._get_by_unique_fields(db, data, fields)
            if db_obj is None:
                db_obj = self.model(**data)
            else:
                for field, value in data.items():
                    setattr(db_obj, field, value)
            db.add(db_obj)
            db_objs.append(db_obj)
        db.commit()
        for db_obj in db_objs:
            db.refresh(db_obj)
        return db_objs

    def remove(self, db: Session, *, obj_id: int) -> ModelType:
        """按主键删除记录."""
        obj = self.get_or_404(db, obj_id)
        db.delete(obj)
        db.commit()
        return obj

    def remove_multi(self, db: Session, *, obj_ids: list[Any]) -> list[ModelType]:
        """批量删除记录."""
        primary_key = cast(Any, list(inspect(self.model).primary_key)[0])  # type: ignore[union-attr]
        statement = select(self.model).where(
            primary_key.in_(obj_ids)
        )
        objs = db.exec(statement).all()
        for obj in objs:
            db.delete(obj)
        db.commit()
        return list(objs)

    def exists(self, db: Session, *, obj_id: Any) -> bool:
        """判断记录是否存在."""
        return self.get(db, obj_id) is not None
