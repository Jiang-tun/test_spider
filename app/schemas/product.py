
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from decimal import Decimal


class ProductOut(BaseModel):
    id: int
    title: str
    price: Optional[Decimal] = None
    source_url: Optional[str] = None
    crawled_at: Optional[datetime] = None

    model_config = {"from_attributes": True}

class ProductIn(BaseModel):
    title: str
    price: Optional[Decimal] = None
    source_url: Optional[str] = None