from pydantic import BaseModel
from datetime import datetime

class WishlistItemBase(BaseModel):
    title: str
    platform: str
    price: float
    image: str
    product_link: str

class WishlistItemCreate(WishlistItemBase):
    pass

class WishlistItemResponse(WishlistItemBase):
    id: str
    user_id: str
    added_at: datetime
