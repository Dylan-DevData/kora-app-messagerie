from fastapi import HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session
from models.block import Block
from models.follow import Follow
from models.user import User
def block_user(username: str, db: Session, viewer: User):
    target = db.scalar(select(User).where(func.lower(User.username) == username.lower()))
    if not target: raise HTTPException(404, "Profil introuvable.")
    if target.id == viewer.id: raise HTTPException(400, "Vous ne pouvez pas vous bloquer vous-même.")
    if not db.scalar(select(Block.id).where(Block.blocker_id == viewer.id, Block.blocked_id == target.id)):
        db.add(Block(blocker_id=viewer.id, blocked_id=target.id))
    for relation in db.scalars(select(Follow).where(or_((Follow.follower_id == viewer.id) & (Follow.followed_id == target.id), (Follow.follower_id == target.id) & (Follow.followed_id == viewer.id)))):
        db.delete(relation)
    db.commit()
    return {"blocked": True}
def unblock_user(username: str, db: Session, viewer: User):
    target = db.scalar(select(User).where(func.lower(User.username) == username.lower()))
    if not target: raise HTTPException(404, "Profil introuvable.")
    row = db.scalar(select(Block).where(Block.blocker_id == viewer.id, Block.blocked_id == target.id))
    if row: db.delete(row); db.commit()
    return {"blocked": False}
def list_blocks(db: Session, viewer: User):
    rows = db.scalars(select(Block).where(Block.blocker_id == viewer.id))
    return [{"username": user.username, "display_name": user.display_name} for row in rows if (user := db.get(User, row.blocked_id))]
