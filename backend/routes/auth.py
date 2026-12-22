from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from db.database import get_db
from middleware.auth_middleware import current_user
from models.user import User
from schemas.auth import LoginIn, RegisterIn, RegisterOut, TokenOut
from schemas.user import UserOut
from controllers.serializers import user_out
from controllers.auth_controller import authenticate, create_account
from config import settings
from middleware.auth_middleware import verify_password
from schemas.matrix import MatrixProvisionIn, MatrixSessionOut
from services.matrix_service import login_matrix, provision_matrix_account
router = APIRouter(prefix="/auth", tags=["authentification"])
@router.post("/register", response_model=RegisterOut, status_code=201)
def register(data: RegisterIn, db: Session = Depends(get_db)):
    return create_account(data, db)
@router.post("/login", response_model=TokenOut)
def login(data: LoginIn, db: Session = Depends(get_db)):
    result = authenticate(data, db)
    if settings.matrix_enabled:
        try:
            result["matrix_session"] = login_matrix(result["user"]["username"], data.password)
        except HTTPException:
            result["matrix_session"] = None
    return result

@router.post("/matrix/session", response_model=MatrixSessionOut)
def matrix_session(data: MatrixProvisionIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    if not verify_password(data.password, user.password_hash):
        raise HTTPException(401, "Mot de passe incorrect.")
    provision_matrix_account(user.username, user.display_name, data.password)
    return login_matrix(user.username, data.password)
@router.get("/me", response_model=UserOut)
def me(user: User = Depends(current_user), db: Session = Depends(get_db)): return user_out(db, user, user, True)
