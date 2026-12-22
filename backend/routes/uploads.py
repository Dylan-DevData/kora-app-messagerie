from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from controllers.upload_controller import save_avatar, save_image
from db.database import get_db
from middleware.auth_middleware import current_user
from models.user import User
from schemas.upload import ImageUploadIn

router = APIRouter(prefix="/uploads", tags=["fichiers"])

@router.post("/avatar", status_code=201)
def avatar(data: ImageUploadIn, viewer: User = Depends(current_user), db: Session = Depends(get_db)):
    result = save_avatar(data, viewer)
    db.commit()
    return result

@router.post("/image", status_code=201)
def image(data: ImageUploadIn, viewer: User = Depends(current_user)):
    return save_image(data)
