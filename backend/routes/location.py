from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from controllers.location_controller import list_followers, my_share, nearby, set_share, stop_share
from db.database import get_db
from middleware.auth_middleware import current_user
from models.user import User
from schemas.location import LocationShareIn

router = APIRouter(prefix="/location", tags=["proximité"])

@router.get("/me")
def status(db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return my_share(db, viewer)

@router.get("/followers")
def followers(db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return list_followers(db, viewer)

@router.put("/me")
def share(data: LocationShareIn, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return set_share(data, db, viewer)

@router.delete("/me")
def stop(db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return stop_share(db, viewer)

@router.get("/nearby")
def nearby_people(radius_km: float = Query(default=5, ge=0.1, le=50), db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return nearby(radius_km, db, viewer)
