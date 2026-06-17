from datetime import timedelta
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from database import SessionLocal
from users.models import User
from users.schemas import UserRegister, UserLogin, UserProfile, RegisterResponse, TokenResponse
from users.crud import create_user, get_user_by_id, get_user_by_username, get_user_by_email, authenticate_user
from users.auth import create_access_token, decode_access_token, ACCESS_TOKEN_EXPIRE_MINUTES
from shop.models import  ProductCategory, Brand, Product, ProductImage, CartItem, Order, OrderItem, Payment, Comment, SavedProduct
from shop.schemas import CommentCreate, CommentUpdate, CommentResponse, SavedProductCreate, SavedProductResponse
from shop.crud import (
    create_comment,
    get_comments,
    get_comment_by_id,
    get_comments_by_product_id,
    get_comments_by_user_id,
    update_comment,
    deactivate_comment,
    delete_comment,
    create_saved_product,
    get_saved_products,
    get_saved_product_by_id,
    get_saved_products_by_user_id,
    get_saved_products_by_product_id,
    delete_saved_product,
    delete_saved_product_by_user_and_product
)


app = FastAPI(
    title="Online Shop API",
    description="FastAPI",
    version="1.0.0"
)


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login/")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token noto'g'ri yoki muddati tugagan",
        headers={"WWW-Authenticate": "Bearer"},
    )

    payload = decode_access_token(token)

    if payload is None:
        raise credentials_exception

    user_id = payload.get("sub")

    if user_id is None:
        raise credentials_exception

    user = get_user_by_id(db=db, user_id=int(user_id))

    if user is None:
        raise credentials_exception

    if not user.is_active:
        raise HTTPException(
            status_code=403,
            detail="Foydalanuvchi faol emas"
        )

    return user


@app.get("/")
def home():
    return {
        "message": "Online Shop API"
    }


@app.post(
    "/auth/register/",
    response_model=RegisterResponse,
    status_code=201
)
def register_view(
    user: UserRegister,
    db: Session = Depends(get_db)
):
    username_exists = get_user_by_username(
        db=db,
        username=user.username
    )

    if username_exists:
        raise HTTPException(
            status_code=400,
            detail="Bu username allaqachon mavjud"
        )

    email_exists = get_user_by_email(
        db=db,
        email=user.email
    )

    if email_exists:
        raise HTTPException(
            status_code=400,
            detail="Bu email allaqachon mavjud"
        )

    return create_user(db=db, user=user)


@app.post(
    "/auth/login/",
    response_model=TokenResponse
)
def login_view(
    user_data: UserLogin,
    db: Session = Depends(get_db)
):
    user = authenticate_user(
        db=db,
        username=user_data.username,
        password=user_data.password
    )

    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Username yoki parol noto'g'ri",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token_expires = timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    access_token = create_access_token(
        data={"sub": str(user.id)},
        expires_delta=access_token_expires
    )

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }


@app.get(
    "/auth/profile/",
    response_model=UserProfile
)
def profile_view(
    current_user: User = Depends(get_current_user)
):
    return current_user




@app.post("/comments/", response_model=CommentResponse)
def create_comment_view(
    comment: CommentCreate,
    db: Session = Depends(get_db)
):
    new_comment = create_comment(db=db, comment=comment)

    if new_comment is None:
        raise HTTPException(
            status_code=404,
            detail="Foydalanuvchi, mahsulot yoki izoh topilmadi"
        )

    return new_comment


@app.get("/comments/", response_model=list[CommentResponse])
def list_comments_view(db: Session = Depends(get_db)):
    return get_comments(db=db)


@app.get("/comments/{comment_id}", response_model=CommentResponse)
def detail_comment_view(
    comment_id: int,
    db: Session = Depends(get_db)
):
    comment = get_comment_by_id(db=db, comment_id=comment_id)

    if comment is None:
        raise HTTPException(
            status_code=404,
            detail="Izoh topilmadi"
        )

    return comment


@app.get(
    "/products/{product_id}/comments/",
    response_model=list[CommentResponse]
)
def product_comments_view(
    product_id: int,
    db: Session = Depends(get_db)
):
    return get_comments_by_product_id(
        db=db,
        product_id=product_id
    )


@app.get(
    "/users/{user_id}/comments/",
    response_model=list[CommentResponse]
)
def user_comments_view(
    user_id: int,
    db: Session = Depends(get_db)
):
    return get_comments_by_user_id(
        db=db,
        user_id=user_id
    )


@app.put("/comments/{comment_id}", response_model=CommentResponse)
def update_comment_view(
    comment_id: int,
    comment: CommentUpdate,
    db: Session = Depends(get_db)
):
    updated_comment = update_comment(
        db=db,
        comment_id=comment_id,
        comment=comment
    )

    if updated_comment is None:
        raise HTTPException(
            status_code=404,
            detail="Izoh topilmadi"
        )

    return updated_comment


@app.patch(
    "/comments/{comment_id}/deactivate/",
    response_model=CommentResponse
)
def deactivate_comment_view(
    comment_id: int,
    db: Session = Depends(get_db)
):
    comment = deactivate_comment(
        db=db,
        comment_id=comment_id
    )

    if comment is None:
        raise HTTPException(
            status_code=404,
            detail="Izoh topilmadi"
        )

    return comment


@app.delete("/comments/{comment_id}")
def delete_comment_view(
    comment_id: int,
    db: Session = Depends(get_db)
):
    deleted_comment = delete_comment(
        db=db,
        comment_id=comment_id
    )

    if deleted_comment is None:
        raise HTTPException(
            status_code=404,
            detail="Izoh topilmadi"
        )

    return {
        "message": "Izoh muvaffaqiyatli o'chirildi"
    }





@app.post("/saved-products/", response_model=SavedProductResponse)
def create_saved_product_view(
    saved: SavedProductCreate,
    db: Session = Depends(get_db)
):
    saved_product = create_saved_product(
        db=db,
        saved=saved
    )

    if saved_product is None:
        raise HTTPException(
            status_code=404,
            detail="Foydalanuvchi yoki mahsulot topilmadi"
        )

    return saved_product


@app.get(
    "/saved-products/",
    response_model=list[SavedProductResponse]
)
def list_saved_products_view(db: Session = Depends(get_db)):
    return get_saved_products(db=db)


@app.get(
    "/saved-products/{saved_id}",
    response_model=SavedProductResponse
)
def detail_saved_product_view(
    saved_id: int,
    db: Session = Depends(get_db)
):
    saved_product = get_saved_product_by_id(
        db=db,
        saved_id=saved_id
    )

    if saved_product is None:
        raise HTTPException(
            status_code=404,
            detail="Saqlangan mahsulot topilmadi"
        )

    return saved_product


@app.get(
    "/users/{user_id}/saved-products/",
    response_model=list[SavedProductResponse]
)
def user_saved_products_view(
    user_id: int,
    db: Session = Depends(get_db)
):
    return get_saved_products_by_user_id(
        db=db,
        user_id=user_id
    )


@app.get(
    "/products/{product_id}/saved-by/",
    response_model=list[SavedProductResponse]
)
def product_saved_by_users_view(
    product_id: int,
    db: Session = Depends(get_db)
):
    return get_saved_products_by_product_id(
        db=db,
        product_id=product_id
    )


@app.delete("/saved-products/{saved_id}")
def delete_saved_product_view(
    saved_id: int,
    db: Session = Depends(get_db)
):
    deleted_saved_product = delete_saved_product(
        db=db,
        saved_id=saved_id
    )

    if deleted_saved_product is None:
        raise HTTPException(
            status_code=404,
            detail="Saqlangan mahsulot topilmadi"
        )

    return {
        "message": "Saqlangan mahsulot muvaffaqiyatli o'chirildi"
    }


@app.delete("/users/{user_id}/saved-products/{product_id}")
def delete_user_saved_product_view(
    user_id: int,
    product_id: int,
    db: Session = Depends(get_db)
):
    deleted_saved_product = delete_saved_product_by_user_and_product(
        db=db,
        user_id=user_id,
        product_id=product_id
    )

    if deleted_saved_product is None:
        raise HTTPException(
            status_code=404,
            detail="Ushbu foydalanuvchi bu mahsulotni saqlamagan"
        )

    return {
        "message": "Mahsulot saqlanganlar ro'yxatidan olib tashlandi"
    }




