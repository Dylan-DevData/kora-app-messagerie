from sqlalchemy import func, select
from sqlalchemy.orm import Session
from models.comment import Comment
from models.follow import Follow
from models.like import Like
from models.post import Post
from models.user import User
def user_out(db: Session, user: User, viewer: User | None = None, private: bool = False) -> dict:
    return {"id": user.id, "email": user.email if private else None, "username": user.username, "display_name": user.display_name, "bio": user.bio, "avatar_url": user.avatar_url,
        "followers_count": db.scalar(select(func.count()).select_from(Follow).where(Follow.followed_id == user.id)) or 0,
        "following_count": db.scalar(select(func.count()).select_from(Follow).where(Follow.follower_id == user.id)) or 0,
        "is_following": bool(viewer and db.scalar(select(Follow.id).where(Follow.follower_id == viewer.id, Follow.followed_id == user.id)))}
def post_out(db: Session, post: Post, viewer: User) -> dict:
    return {"id": post.id, "content": post.content, "media_url": post.media_url, "created_at": post.created_at, "author": user_out(db, post.author, viewer),
        "likes_count": db.scalar(select(func.count()).select_from(Like).where(Like.post_id == post.id)) or 0,
        "comments_count": db.scalar(select(func.count()).select_from(Comment).where(Comment.post_id == post.id)) or 0,
        "liked_by_me": bool(db.scalar(select(Like.id).where(Like.post_id == post.id, Like.user_id == viewer.id)))}
