"""Item CRUD."""

from __future__ import annotations

from app.crud.base import CRUDBase
from app.models.item import Item


class CRUDItem(CRUDBase[Item]):
    pass
