from fastapi import HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session
from middleware.auth_middleware import hash_password, token_for, verify_password
from models.user import User
from schemas.auth import LoginIn, RegisterIn
from controllers.serializers import user_out
from config import settings
from services.matrix_service import provision_matrix_account

def create_account(data: RegisterIn, db: Session) -> dict:
    email = str(data.email).lower()
    if db.scalar(select(User.id).where(or_(func.lower(User.email) == email, func.lower(User.username) == data.username.lower()))):
        raise HTTPException(409, "Cet e-mail ou nom d’utilisateur est déjà utilisé.")
    user = User(email=email, username=data.username.lower(), display_name=data.display_name.strip(), password_hash=hash_password(data.password))
    matrix_status = "not_configured"
    if settings.matrix_enabled:
        try:
            provision_matrix_account(user.username, user.display_name, data.password)
            matrix_status = "ready"
        except HTTPException:
            matrix_status = "setup_needed"
    db.add(user); db.commit(); db.refresh(user)
    return {**user_out(db, user, user, True), "matrix_status": matrix_status}

def authenticate(data: LoginIn, db: Session) -> dict:
    user = db.scalar(select(User).where(func.lower(User.email) == str(data.email).lower()))
    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(401, "E-mail ou mot de passe incorrect.")
    if user.is_suspended:
        raise HTTPException(403, "Ce compte est temporairement suspendu.")
    return {"access_token": token_for(user), "user": user_out(db, user, user, True)}
