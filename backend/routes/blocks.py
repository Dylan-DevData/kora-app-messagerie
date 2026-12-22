from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from controllers.block_controller import block_user, list_blocks, unblock_user
from db.database import get_db
from middleware.auth_middleware import current_user
from models.user import User

router = APIRouter(prefix="/blocks", tags=["sécurité"])

@router.get("")
def index(db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return list_blocks(db, viewer)

@router.put("/{username}")
def block(username: str, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return block_user(username, db, viewer)

@router.delete("/{username}")
def unblock(username: str, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return unblock_user(username, db, viewer)
