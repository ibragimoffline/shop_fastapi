from fastapi import FastAPI
from users.models import User
from shop.models import ProductCategory, Brand,  Product, CartItem, Order, OrderItem, Payment, ProductReview

app = FastAPI(
    title="Shop API",
    description="FastAPI",
    version="1.0.0"
)


@app.get("/")
def home():
    return {
        "message": "Shop API"
    }