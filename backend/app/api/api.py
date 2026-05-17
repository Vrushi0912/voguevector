from fastapi import APIRouter
from app.api.products import router as products_router
from app.api.search import router as search_router
from app.api.intelligence import router as intelligence_router
from app.api.auth import router as auth_router
from app.api.wishlist import router as wishlist_router
from app.api.price_history import router as price_history_router
from app.api.alerts import router as alerts_router

api_router = APIRouter()
api_router.include_router(auth_router, prefix="/auth", tags=["auth"])
api_router.include_router(products_router, prefix="/products", tags=["products"])
api_router.include_router(search_router, prefix="/search", tags=["search"])
api_router.include_router(intelligence_router, prefix="/intelligence", tags=["intelligence"])
api_router.include_router(wishlist_router, prefix="/wishlist", tags=["wishlist"])
api_router.include_router(price_history_router, prefix="/products", tags=["price-history"])
api_router.include_router(alerts_router, prefix="/alerts", tags=["alerts"])
