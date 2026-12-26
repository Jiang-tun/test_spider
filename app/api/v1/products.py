from fastapi import APIRouter, Depends
from app.schemas.product import ProductOut, ProductIn
from app.models.product import Product
from app.core.database import get_session
from sqlmodel import Session, select

router = APIRouter()
@router.get("",response_model = list[ProductOut])
def list_products(
        limit: int = 10,
        offset: int = 0,
        session: Session = Depends(get_session)
):
    stmt = select(Product).order_by(Product.crawled_at.desc()).limit(limit).offset(offset)
    return session.exec(stmt).all()

@router.post("/batch")
def create_products(payloads: list[ProductIn], session: Session = Depends(get_session)):
    results = []
    for payload in payloads:
        source_url = (payload.source_url or "")[:250]
        title = payload.title[:255]

        existing = session.exec(
            select(Product).where(Product.source_url == source_url)
        ).first()
        if existing:
            existing.title = title
            existing.price = payload.price
            session.add(existing)
            results.append(existing)
        else:
            product = Product(**payload.dict())
            session.add(product)
            results.append(product)
    session.commit()
    return {"count": len(results)}