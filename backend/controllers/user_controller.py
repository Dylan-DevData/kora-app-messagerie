from fastapi import HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session
from controllers.serializers import post_out, user_out
from controllers.notification_controller import notify
from models.block import Block
from models.follow import Follow
from models.post import Post
from models.user import User
from schemas.user import ProfileUpdate

def search_profiles(q: str, db: Session, viewer: User):
    blocked = select(Block.blocked_id).where(Block.blocker_id == viewer.id)
    blocked_by = select(Block.blocker_id).where(Block.blocked_id == viewer.id)
    stmt = select(User).where(User.id != viewer.id, User.id.not_in(blocked), User.id.not_in(blocked_by)).order_by(User.username).limit(30)
    if q.strip(): stmt = stmt.where(or_(User.username.ilike(f"%{q.strip()}%"), User.display_name.ilike(f"%{q.strip()}%")))
    return [user_out(db, person, viewer) for person in db.scalars(stmt)]
def edit_profile(data: ProfileUpdate, db: Session, viewer: User):
    display_name = data.display_name.strip()
    if not display_name: raise HTTPException(422, "Le nom affiché ne peut pas être vide.")
    viewer.display_name = display_name; viewer.bio = data.bio.strip(); viewer.avatar_url = data.avatar_url
    db.commit(); db.refresh(viewer)
    return user_out(db, viewer, viewer, True)
def get_profile(username: str, db: Session, viewer: User):
    user = db.scalar(select(User).where(func.lower(User.username) == username.lower()))
    if not user: raise HTTPException(404, "Profil introuvable.")
    viewer_blocked = db.scalar(select(Block.id).where(Block.blocker_id == viewer.id, Block.blocked_id == user.id))
    if db.scalar(select(Block.id).where(Block.blocker_id == user.id, Block.blocked_id == viewer.id)):
        raise HTTPException(404, "Profil introuvable.")
    posts = [] if viewer_blocked else db.scalars(select(Post).where(Post.author_id == user.id).order_by(Post.created_at.desc()).limit(50)).all()
    return {"user": user_out(db, user, viewer, user.id == viewer.id), "posts": [post_out(db, post, viewer) for post in posts]}
def follow_profile(username: str, db: Session, viewer: User):
    target = db.scalar(select(User).where(func.lower(User.username) == username.lower()))
    if not target: raise HTTPException(404, "Profil introuvable.")
    if target.id == viewer.id: raise HTTPException(400, "Vous ne pouvez pas vous suivre vous-même.")
    if not db.scalar(select(Follow.id).where(Follow.follower_id == viewer.id, Follow.followed_id == target.id)):
        db.add(Follow(follower_id=viewer.id, followed_id=target.id)); notify(db, target.id, viewer.id, "follow"); db.commit()
    return {"following": True}
def unfollow_profile(username: str, db: Session, viewer: User):
    target = db.scalar(select(User).where(func.lower(User.username) == username.lower()))
    if not target: raise HTTPException(404, "Profil introuvable.")
    link = db.scalar(select(Follow).where(Follow.follower_id == viewer.id, Follow.followed_id == target.id))
    if link: db.delete(link); db.commit()
    return {"following": False}
