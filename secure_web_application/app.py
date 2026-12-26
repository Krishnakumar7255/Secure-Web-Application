from fastapi import FastAPI, Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from sqlalchemy import select
import jwt

from database import Base, engine, get_db
from models import User, Note
from schemas import RegisterIn, LoginIn, UserOut, TokenOut, NoteIn, NoteOut
from security import hash_password, verify_password, create_access_token, decode_access_token
from rate_limit import limit_auth_requests

Base.metadata.create_all(bind=engine)
app = FastAPI(title="Secure Notes API", version="1.0.0")
bearer = HTTPBearer()


def current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
    db: Session = Depends(get_db)
) -> User:
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = int(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError, TypeError):
        raise HTTPException(status_code=401, detail="Invalid or expired access token")
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=401, detail="Account no longer exists")
    return user


def admin_user(user: User = Depends(current_user)) -> User:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Administrator access required")
    return user


@app.get("/")
def root():
    return {"message": "Secure Notes API", "docs": "/docs"}


@app.post("/register", response_model=UserOut, status_code=201)
def register(
    payload: RegisterIn,
    request: Request,
    db: Session = Depends(get_db),
    _: None = Depends(limit_auth_requests)
):
    email = str(payload.email).lower()
    existing = db.scalar(select(User).where(User.email == email))
    if existing:
        raise HTTPException(status_code=409, detail="Email is already registered")
    user = User(email=email, password_hash=hash_password(payload.password), role="user")
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@app.post("/login", response_model=TokenOut)
def login(
    payload: LoginIn,
    request: Request,
    db: Session = Depends(get_db),
    _: None = Depends(limit_auth_requests)
):
    email = str(payload.email).lower()
    user = db.scalar(select(User).where(User.email == email))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    return {"access_token": create_access_token(str(user.id), user.role)}


@app.get("/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return user


@app.get("/admin/users", response_model=list[UserOut])
def list_users(_: User = Depends(admin_user), db: Session = Depends(get_db)):
    return list(db.scalars(select(User).order_by(User.id)).all())


@app.post("/notes", response_model=NoteOut, status_code=201)
def create_note(payload: NoteIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    note = Note(title=payload.title.strip(), body=payload.body, owner_id=user.id)
    db.add(note)
    db.commit()
    db.refresh(note)
    return note


@app.get("/notes", response_model=list[NoteOut])
def list_notes(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return list(db.scalars(
        select(Note).where(Note.owner_id == user.id).order_by(Note.id.desc())
    ).all())


@app.delete("/notes/{note_id}", status_code=204)
def delete_note(note_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    note = db.scalar(select(Note).where(Note.id == note_id, Note.owner_id == user.id))
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    db.delete(note)
    db.commit()
    return None
