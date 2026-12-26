"""Item 业务逻辑."""

from __future__ import annotations

from app.crud.item import CRUDItem
from app.services.base import ServiceBase


class ItemService(ServiceBase[CRUDItem]):
    pass
