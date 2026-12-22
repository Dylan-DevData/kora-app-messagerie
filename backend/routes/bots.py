from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from controllers.bot_controller import create_bot, deactivate_bot, list_bots
from db.database import get_db
from middleware.auth_middleware import current_user
from models.user import User
from schemas.bot import BotCreate

router = APIRouter(prefix="/bots", tags=["développeurs"])

@router.get("")
def index(db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return list_bots(db, viewer)

@router.post("", status_code=201)
def create(data: BotCreate, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return create_bot(data, db, viewer)

@router.delete("/{bot_id}")
def revoke(bot_id: int, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return deactivate_bot(bot_id, db, viewer)
