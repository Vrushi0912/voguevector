from fastapi import APIRouter, Depends, HTTPException, status
from typing import List
from app.core.database import get_db
from app.api.dependencies import get_current_user
from app.models.wishlist import WishlistItemCreate, WishlistItemResponse
from bson import ObjectId
from datetime import datetime

router = APIRouter()

@router.post("/", response_model=WishlistItemResponse)
async def add_to_wishlist(
    item: WishlistItemCreate,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_db)
):
    item_dict = item.model_dump()
    item_dict["user_id"] = str(current_user["_id"])
    item_dict["added_at"] = datetime.utcnow()
    
    # Check if duplicate exists for this user
    duplicate = await db["wishlist"].find_one({
        "user_id": item_dict["user_id"],
        "product_link": item_dict["product_link"]
    })
    
    if duplicate:
        raise HTTPException(status_code=400, detail="Item already in wishlist")
        
    result = await db["wishlist"].insert_one(item_dict)
    
    created_item = await db["wishlist"].find_one({"_id": result.inserted_id})
    return WishlistItemResponse(
        id=str(created_item["_id"]),
        **{k: v for k, v in created_item.items() if k != "_id"}
    )

@router.get("/", response_model=List[WishlistItemResponse])
async def get_wishlist(
    current_user: dict = Depends(get_current_user),
    db = Depends(get_db)
):
    cursor = db["wishlist"].find({"user_id": str(current_user["_id"])}).sort("added_at", -1)
    items = await cursor.to_list(length=100)
    
    return [
        WishlistItemResponse(id=str(item["_id"]), **{k: v for k, v in item.items() if k != "_id"})
        for item in items
    ]

@router.delete("/{item_id}", response_model=dict)
async def remove_from_wishlist(
    item_id: str,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_db)
):
    try:
        obj_id = ObjectId(item_id)
    except:
        raise HTTPException(status_code=400, detail="Invalid Item ID")
        
    result = await db["wishlist"].delete_one({
        "_id": obj_id,
        "user_id": str(current_user["_id"])
    })
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Item not found or unauthorized")
        
    return {"status": "success", "message": "Item deleted from wishlist"}
