from sqlalchemy.orm import Session
from .models import User
from .schemas import UserRegister
from .auth import hash_password, verify_password


def get_user_by_id(db: Session, user_id: int):
    return db.query(User).filter(User.id == user_id).first()


def get_user_by_username(db: Session, username: str):
    return db.query(User).filter(User.username == username).first()


def get_user_by_email(db: Session, email: str):
    return db.query(User).filter(User.email == email).first()


def create_user(db: Session, user: UserRegister):
    new_user = User(
        username=user.username,
        email=user.email,
        hashed_password=hash_password(user.password),
        first_name=user.first_name,
        last_name=user.last_name,
        phone=user.phone
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return new_user


def authenticate_user(
    db: Session,
    username: str,
    password: str
):
    user = get_user_by_username(db=db, username=username)

    if user is None:
        return None

    if not verify_password(password, user.hashed_password):
        return None

    return user
