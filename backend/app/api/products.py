from fastapi import APIRouter, HTTPException, Depends
from typing import List
from app.models.product import ProductCreate, ProductInDB, ProductBase
from app.core.database import db

router = APIRouter()

@router.post("/", response_model=ProductInDB)
async def create_product(product: ProductCreate):
    product_dict = product.model_dump()
    result = await db["products"].insert_one(product_dict)
    created_product = await db["products"].find_one({"_id": result.inserted_id})
    # Convert ObjectId to string
    if created_product:
        created_product["_id"] = str(created_product["_id"])
    return created_product

@router.get("/", response_model=List[ProductInDB])
async def list_products(skip: int = 0, limit: int = 50):
    cursor = db["products"].find().skip(skip).limit(limit)
    products = await cursor.to_list(length=limit)
    for product in products:
        product["_id"] = str(product["_id"])
    return products
