from sqlalchemy.orm import Session
from sqlalchemy import or_
from .models import User
from .schemas import UserRegister, UserRoleUpdate, UserStatusUpdate, UserUpdate
from .auth import hash_password, verify_password


def get_user_by_id(db: Session, user_id: int):
    return db.query(User).filter(User.id == user_id).first()


def get_user_by_username(db: Session, username: str):
    return db.query(User).filter(User.username == username).first()


def get_user_by_email(db: Session, email: str):
    return db.query(User).filter(User.email == email).first()


def get_users(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    search: str | None = None,
    is_active: bool | None = None,
    is_staff: bool | None = None,
    is_superuser: bool | None = None
):
    query = db.query(User)

    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                User.username.ilike(term),
                User.email.ilike(term),
                User.first_name.ilike(term),
                User.last_name.ilike(term),
                User.phone.ilike(term)
            )
        )

    if is_active is not None:
        query = query.filter(User.is_active == is_active)

    if is_staff is not None:
        query = query.filter(User.is_staff == is_staff)

    if is_superuser is not None:
        query = query.filter(User.is_superuser == is_superuser)

    return query.offset(skip).limit(limit).all()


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


def update_user(db: Session, db_user: User, user_data: UserUpdate):
    update_data = user_data.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        setattr(db_user, field, value)

    db.commit()
    db.refresh(db_user)

    return db_user


def change_user_password(db: Session, db_user: User, new_password: str):
    db_user.hashed_password = hash_password(new_password)
    db.commit()
    db.refresh(db_user)

    return db_user


def update_user_status(db: Session, db_user: User, status_data: UserStatusUpdate):
    db_user.is_active = status_data.is_active
    db.commit()
    db.refresh(db_user)

    return db_user


def update_user_role(db: Session, db_user: User, role_data: UserRoleUpdate):
    db_user.is_staff = role_data.is_staff
    db_user.is_superuser = role_data.is_superuser
    db.commit()
    db.refresh(db_user)

    return db_user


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
