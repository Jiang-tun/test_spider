"""ItemService 单元测试（sqlite 内存库）."""

from __future__ import annotations

from sqlmodel import Session

from app.crud.item import CRUDItem
from app.models.item import Item
from app.schemas.item import ItemCreate, ItemUpdate
from app.services.item_service import ItemService


def test_service_create_get_update_delete(db_session: Session) -> None:
    """Service 层增删改查全链路."""
    service = ItemService(db_session, CRUDItem(Item))

    # 创建
    created = service.create(ItemCreate(title="t1", description="d1", price=1.5))
    assert created.id is not None
    assert created.title == "t1"

    # 获取
    fetched = service.get(created.id)
    assert fetched.id == created.id

    # 更新（exclude_unset 语义）
    updated = service.update(created.id, ItemUpdate(title="t2"))
    assert updated.title == "t2"
    assert updated.description == "d1"

    # 删除
    deleted = service.delete(created.id)
    assert deleted.id == created.id


def test_service_get_missing_raises(db_session: Session) -> None:
    """获取不存在的记录抛出 NotFoundError（404 语义）."""
    import pytest

    from app.core.exceptions import NotFoundError

    service = ItemService(db_session, CRUDItem(Item))
    with pytest.raises(NotFoundError):
        service.get(999999)
