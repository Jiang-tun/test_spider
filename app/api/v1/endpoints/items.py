"""Items 分页 CRUD 示例端点（demo 业务域，可替换为实际业务接口）."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi_filter import FilterDepends

from app.api.deps import CurrentUser, DBSession
from app.crud.item import CRUDItem
from app.models.item import Item
from app.schemas.common import PageResponse, Response
from app.schemas.item import ItemCreate, ItemFilter, ItemRead, ItemUpdate
from app.services.item_service import ItemService

router = APIRouter()


def get_service(db: DBSession) -> ItemService:
    return ItemService(db, CRUDItem(Item))


ItemServiceDep = Annotated[ItemService, Depends(get_service)]


@router.get(
    "",
    response_model=PageResponse[ItemRead],
    summary="分页查询 Item",
)
def list_items(
    filter_params: Annotated[ItemFilter, FilterDepends(ItemFilter, by_alias=True)],
    service: ItemServiceDep,
):
    return service.list_page_objs(filter_params)


@router.post(
    "",
    response_model=Response[ItemRead],
    summary="创建 Item",
)
def create_item(
    payload: ItemCreate,
    service: ItemServiceDep,
    current_user: CurrentUser,
) -> Response[ItemRead]:
    data: ItemRead = service.create(payload)
    return Response(data=data)


@router.get(
    "/{item_id}",
    response_model=Response[ItemRead],
    summary="获取单个 Item",
)
def get_item(
    item_id: int,
    service: ItemServiceDep,
) -> Response[ItemRead]:
    data: ItemRead = service.get(item_id)
    return Response(data=data)


@router.patch(
    "/{item_id}",
    response_model=Response[ItemRead],
    summary="更新 Item",
)
def update_item(
    item_id: int,
    payload: ItemUpdate,
    service: ItemServiceDep,
) -> Response[ItemRead]:
    data: ItemRead = service.update(item_id, payload)
    return Response(data=data)


@router.delete(
    "/{item_id}",
    response_model=Response[ItemRead],
    summary="删除 Item",
)
def delete_item(
    item_id: int,
    service: ItemServiceDep,
) -> Response[ItemRead]:
    data: ItemRead = service.delete(item_id)
    return Response(data=data)
