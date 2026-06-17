from sqlalchemy.orm import Session
from users.models import User
from .models import Product, Comment, SavedProduct
from .schemas import CommentCreate, CommentUpdate, SavedProductCreate


def create_comment(db: Session, comment: CommentCreate):
    db_user = db.query(User).filter(User.id == comment.user_id).first()

    if db_user is None:
        return None

    db_product = (
        db.query(Product)
        .filter(Product.id == comment.product_id)
        .first()
    )

    if db_product is None:
        return None

    if comment.parent_id is not None:
        parent_comment = (
            db.query(Comment)
            .filter(Comment.id == comment.parent_id)
            .first()
        )

        if parent_comment is None:
            return None

    new_comment = Comment(
        text=comment.text,
        rating=comment.rating,
        user_id=comment.user_id,
        product_id=comment.product_id,
        parent_id=comment.parent_id
    )

    db.add(new_comment)
    db.commit()
    db.refresh(new_comment)

    return new_comment


def get_comments(db: Session):
    return db.query(Comment).all()


def get_comment_by_id(db: Session, comment_id: int):
    return (
        db.query(Comment)
        .filter(Comment.id == comment_id)
        .first()
    )


def get_comments_by_product_id(db: Session, product_id: int):
    return (
        db.query(Comment)
        .filter(Comment.product_id == product_id)
        .all()
    )


def get_comments_by_user_id(db: Session, user_id: int):
    return (
        db.query(Comment)
        .filter(Comment.user_id == user_id)
        .all()
    )


def update_comment(
    db: Session,
    comment_id: int,
    comment: CommentUpdate
):
    db_comment = (
        db.query(Comment)
        .filter(Comment.id == comment_id)
        .first()
    )

    if db_comment is None:
        return None

    db_comment.text = comment.text
    db_comment.rating = comment.rating

    db.commit()
    db.refresh(db_comment)

    return db_comment


def deactivate_comment(db: Session, comment_id: int):
    db_comment = (
        db.query(Comment)
        .filter(Comment.id == comment_id)
        .first()
    )

    if db_comment is None:
        return None

    db_comment.is_active = False

    db.commit()
    db.refresh(db_comment)

    return db_comment


def delete_comment(db: Session, comment_id: int):
    db_comment = (
        db.query(Comment)
        .filter(Comment.id == comment_id)
        .first()
    )

    if db_comment is None:
        return None

    db.delete(db_comment)
    db.commit()

    return db_comment




def create_saved_product(db: Session, saved: SavedProductCreate):
    db_user = db.query(User).filter(User.id == saved.user_id).first()

    if db_user is None:
        return None

    db_product = (
        db.query(Product)
        .filter(Product.id == saved.product_id)
        .first()
    )

    if db_product is None:
        return None

    already_saved = (
        db.query(SavedProduct)
        .filter(
            SavedProduct.user_id == saved.user_id,
            SavedProduct.product_id == saved.product_id
        )
        .first()
    )

    if already_saved:
        return already_saved

    new_saved_product = SavedProduct(
        user_id=saved.user_id,
        product_id=saved.product_id
    )

    db.add(new_saved_product)
    db.commit()
    db.refresh(new_saved_product)

    return new_saved_product


def get_saved_products(db: Session):
    return db.query(SavedProduct).all()


def get_saved_product_by_id(db: Session, saved_id: int):
    return (
        db.query(SavedProduct)
        .filter(SavedProduct.id == saved_id)
        .first()
    )


def get_saved_products_by_user_id(db: Session, user_id: int):
    return (
        db.query(SavedProduct)
        .filter(SavedProduct.user_id == user_id)
        .all()
    )


def get_saved_products_by_product_id(db: Session, product_id: int):
    return (
        db.query(SavedProduct)
        .filter(SavedProduct.product_id == product_id)
        .all()
    )


def delete_saved_product(db: Session, saved_id: int):
    db_saved = (
        db.query(SavedProduct)
        .filter(SavedProduct.id == saved_id)
        .first()
    )

    if db_saved is None:
        return None

    db.delete(db_saved)
    db.commit()

    return db_saved


def delete_saved_product_by_user_and_product(
    db: Session,
    user_id: int,
    product_id: int
):
    db_saved = (
        db.query(SavedProduct)
        .filter(
            SavedProduct.user_id == user_id,
            SavedProduct.product_id == product_id
        )
        .first()
    )

    if db_saved is None:
        return None

    db.delete(db_saved)
    db.commit()

    return db_saved





