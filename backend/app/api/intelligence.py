from fastapi import APIRouter
from typing import List, Dict
from pydantic import BaseModel
from app.models.product import ProductCreate
from app.services.intelligence import compare_products, generate_outfit

router = APIRouter()

class ComparisonRequest(BaseModel):
    products: List[ProductCreate]

@router.post("/compare")
async def get_comparison(req: ComparisonRequest):
    results = compare_products(req.products)
    return results

@router.get("/outfit/recommend")
async def recommend_outfit(user_budget: float, occasion: str, style_preference: str):
    """
    Uses user preferences to mock build an outfit recommendation.
    """
    # Mock return, normally queries the DB and runs the `generate_outfit` service logic
    return {
        "recommendation_id": "outfit_123",
        "user_budget": user_budget,
        "occasion": occasion,
        "style": style_preference,
        "bundle_cost": round(user_budget * 0.85, 2),
        "items": ["top1_id", "bottom_5_id", "shoes_9_id"]
    }
