from fastapi import HTTPException
from sqlalchemy import or_, select
from sqlalchemy.orm import Session
from controllers.serializers import post_out, user_out
from controllers.notification_controller import notify
from models.block import Block
from models.comment import Comment
from models.follow import Follow
from models.like import Like
from models.post import Post
from models.user import User
from schemas.comment import CommentIn
from schemas.post import PostIn

def get_feed(db: Session, viewer: User):
    followed = select(Follow.followed_id).where(Follow.follower_id == viewer.id)
    blocked = select(Block.blocked_id).where(Block.blocker_id == viewer.id)
    blocked_by = select(Block.blocker_id).where(Block.blocked_id == viewer.id)
    posts = db.scalars(select(Post).where(or_(Post.author_id == viewer.id, Post.author_id.in_(followed)), Post.author_id.not_in(blocked), Post.author_id.not_in(blocked_by)).order_by(Post.created_at.desc()).limit(100)).all()
    return [post_out(db, post, viewer) for post in posts]
def publish(data: PostIn, db: Session, viewer: User):
    content = data.content.strip()
    if not content and not data.media_url: raise HTTPException(422, "Ajoutez un texte ou une image.")
    if data.media_url and not data.media_url.startswith("/uploads/"): raise HTTPException(422, "L’image doit provenir du stockage local de développement KORA.")
    post = Post(author_id=viewer.id, content=content, media_url=data.media_url); db.add(post); db.commit(); db.refresh(post)
    return post_out(db, post, viewer)
def remove_post(post_id: int, db: Session, viewer: User):
    post = db.get(Post, post_id)
    if not post: raise HTTPException(404, "Publication introuvable.")
    if post.author_id != viewer.id: raise HTTPException(403, "Vous pouvez uniquement supprimer vos publications.")
    db.delete(post); db.commit()
def add_like(post_id: int, db: Session, viewer: User):
    post = db.get(Post, post_id)
    if not post: raise HTTPException(404, "Publication introuvable.")
    if not db.scalar(select(Like.id).where(Like.user_id == viewer.id, Like.post_id == post_id)):
        db.add(Like(user_id=viewer.id, post_id=post_id)); notify(db, post.author_id, viewer.id, "like", post_id); db.commit()
    return {"liked": True}
def remove_like(post_id: int, db: Session, viewer: User):
    link = db.scalar(select(Like).where(Like.user_id == viewer.id, Like.post_id == post_id))
    if link: db.delete(link); db.commit()
    return {"liked": False}
def list_comments(post_id: int, db: Session, viewer: User):
    post = db.get(Post, post_id)
    if not post: raise HTTPException(404, "Publication introuvable.")
    rows = db.scalars(select(Comment).where(Comment.post_id == post_id).order_by(Comment.created_at.asc()).limit(100)).all()
    return [{"id": item.id, "content": item.content, "created_at": item.created_at, "user": user_out(db, db.get(User, item.user_id), viewer)} for item in rows]
def create_comment(post_id: int, data: CommentIn, db: Session, viewer: User):
    post = db.get(Post, post_id)
    if not post: raise HTTPException(404, "Publication introuvable.")
    content = data.content.strip()
    if not content: raise HTTPException(422, "Le commentaire ne peut pas être vide.")
    comment = Comment(post_id=post_id, user_id=viewer.id, content=content); db.add(comment); notify(db, post.author_id, viewer.id, "comment", post_id); db.commit(); db.refresh(comment)
    return {"id": comment.id, "content": comment.content, "created_at": comment.created_at, "user": user_out(db, viewer, viewer)}
