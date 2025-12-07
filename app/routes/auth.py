import datetime as dt, bcrypt, jwt
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from fastapi.security import OAuth2PasswordBearer
from app.db.database import get_db
from app.db import crud
from app.security.validation import SignupIn, LoginIn, TokenOut
from app.utils.config import settings

router = APIRouter(prefix="/auth", tags=["auth"])
oauth2 = OAuth2PasswordBearer(tokenUrl="/auth/login")

def _hash_pw(p: str) -> str:
    return bcrypt.hashpw(p.encode(), bcrypt.gensalt()).decode()

def _verify(p: str, h: str) -> bool:
    return bcrypt.checkpw(p.encode(), h.encode())

@router.post("/signup", response_model=TokenOut)
def signup(payload: SignupIn, db: Session = Depends(get_db)):
    if crud.get_user_by_email(db, payload.email):
        raise HTTPException(400, "Email already registered")
    user = crud.create_user(db, payload.email, _hash_pw(payload.password))
    return _issue_token(db, user.id)

@router.post("/login", response_model=TokenOut)
def login(payload: LoginIn, db: Session = Depends(get_db)):
    user = crud.get_user_by_email(db, payload.email)
    if not user or not _verify(payload.password, user.password_hash):
        raise HTTPException(401, "Invalid credentials")
    return _issue_token(db, user.id)

def _issue_token(db: Session, user_id):
    exp = dt.datetime.utcnow() + dt.timedelta(minutes=settings.JWT_EXPIRE_MIN)
    token = jwt.encode({"sub": str(user_id), "exp": exp}, settings.JWT_SECRET, algorithm=settings.JWT_ALG)
    crud.create_session(db, user_id, token, exp)
    return TokenOut(access_token=token)
