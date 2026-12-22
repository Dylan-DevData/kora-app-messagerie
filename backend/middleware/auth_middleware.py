from datetime import datetime, timedelta, timezone
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash
from sqlalchemy.orm import Session
from config import settings
from db.database import get_db
from models.user import User

password_hash = PasswordHash.recommended()
bearer = HTTPBearer(auto_error=False)
def hash_password(raw: str) -> str: return password_hash.hash(raw)
def verify_password(raw: str, hashed: str) -> bool: return password_hash.verify(raw, hashed)
def token_for(user: User) -> str: return jwt.encode({"sub": str(user.id), "exp": datetime.now(timezone.utc) + timedelta(days=7)}, settings.secret_key, algorithm="HS256")
def current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer), db: Session = Depends(get_db)) -> User:
    if credentials is None: raise HTTPException(401, "Connectez-vous pour continuer.")
    try: user_id = int(jwt.decode(credentials.credentials, settings.secret_key, algorithms=["HS256"])["sub"])
    except Exception: raise HTTPException(401, "Session invalide. Reconnectez-vous.")
    user = db.get(User, user_id)
    if not user: raise HTTPException(401, "Session introuvable.")
    if user.is_suspended: raise HTTPException(403, "Ce compte est temporairement suspendu.")
    return user
