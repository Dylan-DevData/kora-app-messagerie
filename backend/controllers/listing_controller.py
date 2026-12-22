from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from models.listing import Listing
from models.user import User
from schemas.listing import ListingIn
def list_listings(db: Session, viewer: User, city: str = ""):
    stmt = select(Listing).where(Listing.status == "available").order_by(Listing.created_at.desc()).limit(100)
    if city.strip(): stmt = stmt.where(Listing.city.ilike(f"%{city.strip()}%"))
    return [{"id": row.id, "seller_id": row.seller_id, "is_mine": row.seller_id == viewer.id, "title": row.title, "description": row.description, "price_xaf": row.price_xaf, "city": row.city, "status": row.status, "created_at": row.created_at} for row in db.scalars(stmt)]
def create_listing(data: ListingIn, db: Session, viewer: User):
    row = Listing(seller_id=viewer.id, title=data.title.strip(), description=data.description.strip(), price_xaf=data.price_xaf, city=data.city.strip())
    db.add(row); db.commit(); db.refresh(row)
    return {"id": row.id, "title": row.title, "description": row.description, "price_xaf": row.price_xaf, "city": row.city, "status": row.status}
def update_listing_status(listing_id: int, status: str, db: Session, viewer: User):
    row = db.get(Listing, listing_id)
    if not row: raise HTTPException(404, "Annonce introuvable.")
    if row.seller_id != viewer.id: raise HTTPException(403, "Vous ne pouvez gérer que vos annonces.")
    if status not in {"available", "reserved", "sold"}: raise HTTPException(422, "État d’annonce invalide.")
    row.status = status; db.commit()
    return {"id": row.id, "status": row.status}
