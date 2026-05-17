"""
VogueVector Product Models
──────────────────────────
Pydantic models for raw scraped products and merged/deduplicated products.
Includes price_history tracking and title normalization for deduplication.
"""
import re
from pydantic import BaseModel, ConfigDict, Field
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone


def normalize_title(title: str) -> str:
    """Lowercase, remove punctuation, collapse whitespace for dedup key."""
    t = title.lower().strip()
    t = re.sub(r"[^\w\s]", "", t)       # remove punctuation
    t = re.sub(r"\s+", " ", t).strip()   # collapse spaces
    return t[:80]


class PriceHistoryEntry(BaseModel):
    price: float
    platform: str
    scraped_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class PlatformPrice(BaseModel):
    price: float
    url: str = ""
    discount: int = 0


class ProductBase(BaseModel):
    """Base schema for products."""
    title: str
    brand: str
    current_price: float
    original_price: float
    discount_percent: int = 0
    rating: float = 0.0
    review_count: int = 0
    image_url: str = ""
    product_url: str = ""
    platform: str = ""
    category: str = ""
    scraped_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ProductCreate(ProductBase):
    """Schema for creating a product."""
    pass


class ScrapedProduct(ProductBase):
    """Schema every scraper MUST return (as a dict matching these fields)."""
    pass


class MergedProduct(BaseModel):
    """The deduplicated product schema returned by the orchestrator."""
    title: str
    title_normalized: str = ""
    brand: str
    category: str = ""
    image_url: str = ""
    rating: float = 0.0
    review_count: int = 0
    ai_score: int = 0
    current_price: float = 0.0        # lowest across platforms
    original_price: float = 0.0
    discount_percent: int = 0
    product_url: str = ""
    platform: str = ""                 # platform with the lowest price
    prices_by_platform: Dict[str, Dict[str, Any]] = Field(default_factory=dict)
    price_history: List[Dict[str, Any]] = Field(default_factory=list)
    scraped_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ProductInDB(ProductBase):
    """Schema for products in the database."""
    id: str = Field(alias="_id")
    title_normalized: str = ""
    ai_score: int = 0
    prices_by_platform: Dict[str, Dict[str, Any]] = Field(default_factory=dict)
    price_history: List[Dict[str, Any]] = Field(default_factory=list)

    model_config = ConfigDict(populate_by_name=True)
