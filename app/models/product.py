
from sqlmodel import SQLModel, Field
from typing import Optional
from datetime import datetime
from decimal import Decimal

class Product(SQLModel, table=True):
    __tablename__ = "products"

    id: Optional[int] = Field(default=None, primary_key=True)
    title: str
    price: Optional[Decimal] = None
    source_url: Optional[str] = None
    crawled_at: Optional[datetime] = None