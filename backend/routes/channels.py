from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from controllers.channel_controller import create_channel_comment, create_channel_poll, create_channel_post, delete_channel_comment, delete_channel_post, list_channel_comments, list_channel_posts, vote_channel_poll
from db.database import get_db
from middleware.auth_middleware import current_user
from models.user import User
from schemas.channel_post import ChannelPostIn
from schemas.channel_poll import ChannelPollCreate, ChannelPollVoteIn
from schemas.channel_comment import ChannelCommentIn

router = APIRouter(prefix="/communities/{slug}/channels/{channel_id}/posts", tags=["canaux"])

@router.get("")
def index(slug: str, channel_id: int, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return list_channel_posts(slug, channel_id, db, viewer)

@router.post("", status_code=201)
def create(slug: str, channel_id: int, data: ChannelPostIn, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return create_channel_post(slug, channel_id, data, db, viewer)

@router.delete("/{post_id}")
def remove(slug: str, channel_id: int, post_id: int, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return delete_channel_post(slug, channel_id, post_id, db, viewer)

@router.get("/{post_id}/comments")
def comments(slug: str, channel_id: int, post_id: int, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return list_channel_comments(slug, channel_id, post_id, db, viewer)

@router.post("/{post_id}/comments", status_code=201)
def comment(slug: str, channel_id: int, post_id: int, data: ChannelCommentIn, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return create_channel_comment(slug, channel_id, post_id, data, db, viewer)

@router.delete("/{post_id}/comments/{comment_id}")
def remove_comment(slug: str, channel_id: int, post_id: int, comment_id: int, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return delete_channel_comment(slug, channel_id, post_id, comment_id, db, viewer)

@router.post("/polls", status_code=201)
def create_poll(slug: str, channel_id: int, data: ChannelPollCreate, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return create_channel_poll(slug, channel_id, data, db, viewer)

@router.put("/polls/{poll_id}/votes")
def vote(slug: str, channel_id: int, poll_id: int, data: ChannelPollVoteIn, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return vote_channel_poll(slug, channel_id, poll_id, data, db, viewer)
