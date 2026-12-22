from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from controllers.listing_controller import create_listing, list_listings, update_listing_status
from db.database import get_db
from middleware.auth_middleware import current_user
from models.user import User
from schemas.listing import ListingIn

router = APIRouter(prefix="/listings", tags=["commerce"])

@router.get("")
def index(city: str = Query(default="", max_length=100), db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return list_listings(db, viewer, city)

@router.post("", status_code=201)
def create(data: ListingIn, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return create_listing(data, db, viewer)

@router.patch("/{listing_id}/status")
def status(listing_id: int, value: str = Query(..., pattern="^(available|reserved|sold)$"), db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return update_listing_status(listing_id, value, db, viewer)
