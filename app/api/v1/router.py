"""v1 总路由."""

from fastapi import APIRouter

from app.api.v1.endpoints import health, items
from app.api.v1 import products
api_router = APIRouter()
api_router.include_router(items.router, prefix="/items", tags=["items"])
api_router.include_router(health.router, prefix="/health", tags=["health"])
api_router.include_router(products.router, prefix="/products", tags=["products"])
