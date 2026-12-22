from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from db.database import get_db
from middleware.auth_middleware import current_user
from models.user import User
from schemas.comment import CommentIn, CommentOut
from schemas.post import PostIn, PostOut
from controllers.post_controller import add_like, create_comment, get_feed, list_comments, publish, remove_like, remove_post
router = APIRouter(tags=["publications"])
@router.get("/feed", response_model=list[PostOut])
def feed(db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return get_feed(db, viewer)
@router.post("/posts", response_model=PostOut, status_code=201)
def create_post(data: PostIn, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return publish(data, db, viewer)
@router.delete("/posts/{post_id}", status_code=204)
def delete_post(post_id: int, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    remove_post(post_id, db, viewer)
@router.put("/posts/{post_id}/like")
def like(post_id: int, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return add_like(post_id, db, viewer)
@router.delete("/posts/{post_id}/like")
def unlike(post_id: int, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return remove_like(post_id, db, viewer)
@router.get("/posts/{post_id}/comments", response_model=list[CommentOut])
def comments(post_id: int, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return list_comments(post_id, db, viewer)
@router.post("/posts/{post_id}/comments", response_model=CommentOut, status_code=201)
def add_comment(post_id: int, data: CommentIn, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return create_comment(post_id, data, db, viewer)
