from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from db.database import get_db
from middleware.auth_middleware import current_user
from models.user import User
from schemas.user import ProfileUpdate, UserOut
from controllers.user_controller import edit_profile, follow_profile, get_profile, search_profiles, unfollow_profile
router = APIRouter(prefix="/users", tags=["profils"])
@router.get("/search", response_model=list[UserOut])
def search_users(q: str = Query(default="", max_length=80), db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return search_profiles(q, db, viewer)
@router.patch("/me", response_model=UserOut)
def update_profile(data: ProfileUpdate, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return edit_profile(data, db, viewer)
@router.get("/{username}")
def profile(username: str, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return get_profile(username, db, viewer)
@router.put("/{username}/follow")
def follow(username: str, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return follow_profile(username, db, viewer)
@router.delete("/{username}/follow")
def unfollow(username: str, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return unfollow_profile(username, db, viewer)
