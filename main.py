from datetime import timedelta
from decimal import Decimal
from fastapi import FastAPI, Depends, HTTPException, Query, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from database import SessionLocal
from users.models import User
from users.schemas import (
    PasswordChange,
    RegisterResponse,
    TokenResponse,
    UserLogin,
    UserProfile,
    UserRegister,
    UserRoleUpdate,
    UserStatusUpdate,
    UserUpdate,
)
from users.crud import (
    authenticate_user,
    change_user_password,
    create_user,
    get_user_by_email,
    get_user_by_id,
    get_user_by_username,
    get_users,
    update_user,
    update_user_role,
    update_user_status,
)
from users.auth import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    create_access_token,
    decode_access_token,
    verify_password,
)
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
from products.crud import (
    create_product,
    delete_product,
    get_product_by_id,
    list_products,
    update_product,
)
from products.schemas import (
    ProductCreateSchema,
    ProductOutSchema,
    ProductUpdateSchema,
)


app = FastAPI(
    title="Online Shop API",
    description="FastAPI",
    version="1.0.0"
)


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token/")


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


def get_current_staff_user(current_user: User = Depends(get_current_user)):
    if not current_user.is_staff and not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bu amal uchun staff huquqi kerak"
        )

    return current_user


def get_current_superuser(current_user: User = Depends(get_current_user)):
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bu amal uchun superuser huquqi kerak"
        )

    return current_user


def create_token_for_user(user: User):
    access_token_expires = timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    access_token = create_access_token(
        data={"sub": str(user.id), "username": user.username},
        expires_delta=access_token_expires
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60
    }


def check_unique_user_fields(
    db: Session,
    username: str | None = None,
    email: str | None = None,
    current_user_id: int | None = None
):
    if username is not None:
        username_exists = get_user_by_username(
            db=db,
            username=username
        )

        if username_exists and username_exists.id != current_user_id:
            raise HTTPException(
                status_code=400,
                detail="Bu username allaqachon mavjud"
            )

    if email is not None:
        email_exists = get_user_by_email(
            db=db,
            email=email
        )

        if email_exists and email_exists.id != current_user_id:
            raise HTTPException(
                status_code=400,
                detail="Bu email allaqachon mavjud"
            )


def ensure_owner_or_staff(owner_id: int, current_user: User):
    if owner_id != current_user.id and not (
        current_user.is_staff or current_user.is_superuser
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bu amal uchun ruxsat yo'q"
        )


def ensure_requested_user_or_staff(user_id: int, current_user: User):
    ensure_owner_or_staff(
        owner_id=user_id,
        current_user=current_user
    )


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
    check_unique_user_fields(
        db=db,
        username=user.username,
        email=user.email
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

    if not user.is_active:
        raise HTTPException(
            status_code=403,
            detail="Foydalanuvchi faol emas"
        )

    return create_token_for_user(user)


@app.post(
    "/auth/token/",
    response_model=TokenResponse
)
def token_view(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    user = authenticate_user(
        db=db,
        username=form_data.username,
        password=form_data.password
    )

    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Username yoki parol noto'g'ri",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=403,
            detail="Foydalanuvchi faol emas"
        )

    return create_token_for_user(user)


@app.get(
    "/auth/profile/",
    response_model=UserProfile
)
def profile_view(
    current_user: User = Depends(get_current_user)
):
    return current_user


@app.get(
    "/auth/me/",
    response_model=UserProfile
)
def me_view(
    current_user: User = Depends(get_current_user)
):
    return current_user


@app.patch(
    "/auth/me/",
    response_model=UserProfile
)
def update_me_view(
    user_data: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    check_unique_user_fields(
        db=db,
        username=user_data.username,
        email=user_data.email,
        current_user_id=current_user.id
    )

    return update_user(
        db=db,
        db_user=current_user,
        user_data=user_data
    )


@app.post("/auth/change-password/")
def change_password_view(
    password_data: PasswordChange,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if not verify_password(
        password_data.current_password,
        current_user.hashed_password
    ):
        raise HTTPException(
            status_code=400,
            detail="Joriy parol noto'g'ri"
        )

    change_user_password(
        db=db,
        db_user=current_user,
        new_password=password_data.new_password
    )

    return {
        "message": "Parol muvaffaqiyatli yangilandi"
    }


@app.post("/auth/deactivate/")
def deactivate_me_view(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    update_user_status(
        db=db,
        db_user=current_user,
        status_data=UserStatusUpdate(is_active=False)
    )

    return {
        "message": "Profil deaktivatsiya qilindi"
    }


@app.get(
    "/users/",
    response_model=list[UserProfile]
)
def list_users_view(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=100),
    search: str | None = Query(default=None, min_length=1),
    is_active: bool | None = None,
    is_staff: bool | None = None,
    is_superuser: bool | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_staff_user)
):
    return get_users(
        db=db,
        skip=skip,
        limit=limit,
        search=search,
        is_active=is_active,
        is_staff=is_staff,
        is_superuser=is_superuser
    )


@app.get(
    "/users/{user_id}",
    response_model=UserProfile
)
def detail_user_view(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_staff_user)
):
    user = get_user_by_id(db=db, user_id=user_id)

    if user is None:
        raise HTTPException(
            status_code=404,
            detail="Foydalanuvchi topilmadi"
        )

    return user


@app.patch(
    "/users/{user_id}",
    response_model=UserProfile
)
def update_user_view(
    user_id: int,
    user_data: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_staff_user)
):
    user = get_user_by_id(db=db, user_id=user_id)

    if user is None:
        raise HTTPException(
            status_code=404,
            detail="Foydalanuvchi topilmadi"
        )

    check_unique_user_fields(
        db=db,
        username=user_data.username,
        email=user_data.email,
        current_user_id=user.id
    )

    return update_user(
        db=db,
        db_user=user,
        user_data=user_data
    )


@app.patch(
    "/users/{user_id}/status/",
    response_model=UserProfile
)
def update_user_status_view(
    user_id: int,
    status_data: UserStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_staff_user)
):
    user = get_user_by_id(db=db, user_id=user_id)

    if user is None:
        raise HTTPException(
            status_code=404,
            detail="Foydalanuvchi topilmadi"
        )

    return update_user_status(
        db=db,
        db_user=user,
        status_data=status_data
    )


@app.patch(
    "/users/{user_id}/role/",
    response_model=UserProfile
)
def update_user_role_view(
    user_id: int,
    role_data: UserRoleUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_superuser)
):
    user = get_user_by_id(db=db, user_id=user_id)

    if user is None:
        raise HTTPException(
            status_code=404,
            detail="Foydalanuvchi topilmadi"
        )

    return update_user_role(
        db=db,
        db_user=user,
        role_data=role_data
    )


@app.post(
    "/products/",
    response_model=ProductOutSchema,
    status_code=201
)
def create_product_view(
    product: ProductCreateSchema,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_staff_user)
):
    return create_product(db=db, data=product)


@app.get(
    "/products/",
    response_model=list[ProductOutSchema]
)
def list_products_view(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=100),
    search: str | None = Query(default=None, min_length=1),
    category_id: int | None = Query(default=None, ge=1),
    brand_id: int | None = Query(default=None, ge=1),
    min_price: Decimal | None = Query(default=None, ge=0),
    max_price: Decimal | None = Query(default=None, ge=0),
    is_available: bool | None = None,
    is_featured: bool | None = None,
    in_stock: bool | None = None,
    ordering: str = Query(default="-created_at"),
    db: Session = Depends(get_db)
):
    return list_products(
        db=db,
        skip=skip,
        limit=limit,
        search=search,
        category_id=category_id,
        brand_id=brand_id,
        min_price=min_price,
        max_price=max_price,
        is_available=is_available,
        is_featured=is_featured,
        in_stock=in_stock,
        ordering=ordering
    )


@app.get(
    "/products/{product_id}",
    response_model=ProductOutSchema
)
def detail_product_view(
    product_id: int,
    db: Session = Depends(get_db)
):
    return get_product_by_id(db=db, product_id=product_id)


@app.patch(
    "/products/{product_id}",
    response_model=ProductOutSchema
)
def update_product_view(
    product_id: int,
    product: ProductUpdateSchema,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_staff_user)
):
    return update_product(
        db=db,
        product_id=product_id,
        data=product
    )


@app.delete("/products/{product_id}")
def delete_product_view(
    product_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_staff_user)
):
    delete_product(db=db, product_id=product_id)

    return {
        "message": "Product muvaffaqiyatli o'chirildi"
    }




@app.post("/comments/", response_model=CommentResponse)
def create_comment_view(
    comment: CommentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    ensure_requested_user_or_staff(
        user_id=comment.user_id,
        current_user=current_user
    )

    new_comment = create_comment(db=db, comment=comment)

    if new_comment is None:
        raise HTTPException(
            status_code=404,
            detail="Foydalanuvchi, mahsulot yoki izoh topilmadi"
        )

    return new_comment


@app.get("/comments/", response_model=list[CommentResponse])
def list_comments_view(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=100),
    search: str | None = Query(default=None, min_length=1),
    product_id: int | None = Query(default=None, ge=1),
    user_id: int | None = Query(default=None, ge=1),
    is_active: bool | None = None,
    rating: int | None = Query(default=None, ge=1, le=5),
    db: Session = Depends(get_db)
):
    return get_comments(
        db=db,
        skip=skip,
        limit=limit,
        search=search,
        product_id=product_id,
        user_id=user_id,
        is_active=is_active,
        rating=rating
    )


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
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    ensure_requested_user_or_staff(
        user_id=user_id,
        current_user=current_user
    )

    return get_comments_by_user_id(
        db=db,
        user_id=user_id
    )


@app.put("/comments/{comment_id}", response_model=CommentResponse)
def update_comment_view(
    comment_id: int,
    comment: CommentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    db_comment = get_comment_by_id(db=db, comment_id=comment_id)

    if db_comment is None:
        raise HTTPException(
            status_code=404,
            detail="Izoh topilmadi"
        )

    ensure_owner_or_staff(
        owner_id=db_comment.user_id,
        current_user=current_user
    )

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
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_staff_user)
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
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    comment = get_comment_by_id(db=db, comment_id=comment_id)

    if comment is None:
        raise HTTPException(
            status_code=404,
            detail="Izoh topilmadi"
        )

    ensure_owner_or_staff(
        owner_id=comment.user_id,
        current_user=current_user
    )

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
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    ensure_requested_user_or_staff(
        user_id=saved.user_id,
        current_user=current_user
    )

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
def list_saved_products_view(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=100),
    user_id: int | None = Query(default=None, ge=1),
    product_id: int | None = Query(default=None, ge=1),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_staff_user)
):
    return get_saved_products(
        db=db,
        skip=skip,
        limit=limit,
        user_id=user_id,
        product_id=product_id
    )


@app.get(
    "/saved-products/{saved_id}",
    response_model=SavedProductResponse
)
def detail_saved_product_view(
    saved_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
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

    ensure_owner_or_staff(
        owner_id=saved_product.user_id,
        current_user=current_user
    )

    return saved_product


@app.get(
    "/users/{user_id}/saved-products/",
    response_model=list[SavedProductResponse]
)
def user_saved_products_view(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    ensure_requested_user_or_staff(
        user_id=user_id,
        current_user=current_user
    )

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
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_staff_user)
):
    return get_saved_products_by_product_id(
        db=db,
        product_id=product_id
    )


@app.delete("/saved-products/{saved_id}")
def delete_saved_product_view(
    saved_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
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

    ensure_owner_or_staff(
        owner_id=saved_product.user_id,
        current_user=current_user
    )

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
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    ensure_requested_user_or_staff(
        user_id=user_id,
        current_user=current_user
    )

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




