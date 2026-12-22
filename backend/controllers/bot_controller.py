import secrets
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from middleware.auth_middleware import password_hash
from models.bot import Bot
from models.user import User
from schemas.bot import BotCreate
def create_bot(data: BotCreate, db: Session, viewer: User):
    username = data.username.lower()
    if db.scalar(select(Bot.id).where(Bot.username == username)): raise HTTPException(409, "Ce nom de bot est déjà pris.")
    token = secrets.token_urlsafe(36)
    bot = Bot(owner_id=viewer.id, username=username, display_name=data.display_name.strip(), description=data.description.strip(), token_hash=password_hash.hash(token))
    db.add(bot); db.commit(); db.refresh(bot)
    return {"id": bot.id, "username": bot.username, "display_name": bot.display_name, "token": token, "warning": "Copiez ce jeton maintenant; il ne sera plus affiché."}
def list_bots(db: Session, viewer: User):
    rows = db.scalars(select(Bot).where(Bot.owner_id == viewer.id).order_by(Bot.created_at.desc()))
    return [{"id": b.id, "username": b.username, "display_name": b.display_name, "description": b.description, "is_active": b.is_active, "created_at": b.created_at} for b in rows]
def deactivate_bot(bot_id: int, db: Session, viewer: User):
    bot = db.get(Bot, bot_id)
    if not bot: raise HTTPException(404, "Bot introuvable.")
    if bot.owner_id != viewer.id: raise HTTPException(403, "Vous ne pouvez gérer que vos bots.")
    bot.is_active = False; bot.token_hash = "revoked"; db.commit()
    return {"active": False}
