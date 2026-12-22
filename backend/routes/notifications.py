from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from controllers.notification_controller import list_notifications, mark_all_read, mark_read
from db.database import get_db
from middleware.auth_middleware import current_user
from models.user import User

router = APIRouter(prefix="/notifications", tags=["notifications"])

@router.get("")
def index(db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return list_notifications(db, viewer)

@router.put("/read-all")
def read_all(db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return mark_all_read(db, viewer)

@router.put("/{notification_id}/read")
def read(notification_id: int, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return mark_read(notification_id, db, viewer)
