from decimal import Decimal
from typing import Optional

from fastapi import status
from fastapi.exceptions import HTTPException
from sqlalchemy import asc, desc, or_
from sqlalchemy.orm import Session

from products.schemas import ProductCreateSchema, ProductUpdateSchema
from shop.models import Brand, Product, ProductCategory


SORT_FIELDS = {
    "created_at": Product.created_at,
    "name": Product.name,
    "price": Product.price,
    "stock": Product.stock,
    "discount_price": Product.discount_price,
}


def get_product_by_id(db: Session, product_id: int):
    product = (
        db.query(Product)
        .filter(Product.id == product_id)
        .first()
    )

    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product topilmadi"
        )

    return product


def _check_category_and_brand(
    db: Session,
    category_id: Optional[int] = None,
    brand_id: Optional[int] = None
):
    if category_id is not None:
        category = (
            db.query(ProductCategory)
            .filter(ProductCategory.id == category_id)
            .first()
        )

        if category is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Kategoriya topilmadi"
            )

    if brand_id is not None:
        brand = (
            db.query(Brand)
            .filter(Brand.id == brand_id)
            .first()
        )

        if brand is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Brand topilmadi"
            )


def _check_unique_product_fields(
    db: Session,
    slug: Optional[str] = None,
    sku: Optional[str] = None,
    current_product_id: Optional[int] = None
):
    if slug is not None:
        product = (
            db.query(Product)
            .filter(Product.slug == slug)
            .first()
        )

        if product and product.id != current_product_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Bu slug allaqachon mavjud"
            )

    if sku is not None:
        product = (
            db.query(Product)
            .filter(Product.sku == sku)
            .first()
        )

        if product and product.id != current_product_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Bu SKU allaqachon mavjud"
            )


def create_product(db: Session, data: ProductCreateSchema):
    _check_category_and_brand(
        db=db,
        category_id=data.category_id,
        brand_id=data.brand_id
    )
    _check_unique_product_fields(db=db, slug=data.slug, sku=data.sku)

    product = Product(**data.model_dump())

    db.add(product)
    db.commit()
    db.refresh(product)

    return product


def list_products(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    search: Optional[str] = None,
    category_id: Optional[int] = None,
    brand_id: Optional[int] = None,
    min_price: Optional[Decimal] = None,
    max_price: Optional[Decimal] = None,
    is_available: Optional[bool] = None,
    is_featured: Optional[bool] = None,
    in_stock: Optional[bool] = None,
    ordering: str = "-created_at"
):
    query = db.query(Product)

    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Product.name.ilike(term),
                Product.slug.ilike(term),
                Product.sku.ilike(term),
                Product.description.ilike(term)
            )
        )

    if category_id is not None:
        query = query.filter(Product.category_id == category_id)

    if brand_id is not None:
        query = query.filter(Product.brand_id == brand_id)

    if min_price is not None:
        query = query.filter(Product.price >= min_price)

    if max_price is not None:
        query = query.filter(Product.price <= max_price)

    if is_available is not None:
        query = query.filter(Product.is_available == is_available)

    if is_featured is not None:
        query = query.filter(Product.is_featured == is_featured)

    if in_stock is not None:
        if in_stock:
            query = query.filter(Product.stock > 0)
        else:
            query = query.filter(Product.stock <= 0)

    direction = desc if ordering.startswith("-") else asc
    field_name = ordering.removeprefix("-")
    sort_field = SORT_FIELDS.get(field_name, Product.created_at)

    return (
        query
        .order_by(direction(sort_field))
        .offset(skip)
        .limit(limit)
        .all()
    )


def update_product(
    db: Session,
    product_id: int,
    data: ProductUpdateSchema
):
    product = get_product_by_id(db=db, product_id=product_id)
    update_data = data.model_dump(exclude_unset=True)

    _check_category_and_brand(
        db=db,
        category_id=update_data.get("category_id"),
        brand_id=update_data.get("brand_id")
    )
    _check_unique_product_fields(
        db=db,
        slug=update_data.get("slug"),
        sku=update_data.get("sku"),
        current_product_id=product.id
    )

    for field, value in update_data.items():
        setattr(product, field, value)

    db.commit()
    db.refresh(product)

    return product


def delete_product(db: Session, product_id: int):
    product = get_product_by_id(db=db, product_id=product_id)

    db.delete(product)
    db.commit()

    return product
