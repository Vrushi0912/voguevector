"""
Price History API — VogueVector
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
GET /api/v1/products/{product_id}/price-history

Returns 90-day price history grouped by platform, suitable for
the PriceHistoryChart component.
"""
from fastapi import APIRouter, HTTPException, Query
from datetime import datetime, timezone, timedelta
from loguru import logger
from bson import ObjectId
import re

router = APIRouter()

PLATFORM_COLORS = {
    "Amazon":   "#F59E0B",
    "Flipkart": "#2874F0",
    "Myntra":   "#A855F7",
    "Ajio":     "#14B8A6",
    "Meesho":   "#F97316",
}


@router.get("/price-history")
async def get_price_history(
    product_id: str = Query(None, description="Product ID or URL (optional if title is provided)"),
    title: str = Query(None, description="Exact product title to lookup"),
    days: int = Query(90, ge=7, le=90, description="Number of days of history"),
):
    """
    Return price history for a product grouped by platform.

    Response schema:
    {
      "product_id": str,
      "title": str,
      "current_price": float,
      "history": {
        "Amazon":   [{"price": 1999, "date": "2026-01-02T10:00:00Z"}, ...],
        "Flipkart": [...],
      },
      "summary": {
        "lowest_ever": float,
        "lowest_platform": str,
        "highest_ever": float,
        "average": float,
        "price_drop_pct": float,
      },
      "platform_colors": { "Amazon": "#F59E0B", ... }
    }
    """
    try:
        from app.core.database import get_db
        database = await get_db()

        # Support title lookup first (safest), then ObjectId, then URL
        query_filter = {}
        if title:
            query_filter = {"title": title}
        elif product_id:
            try:
                query_filter = {"_id": ObjectId(product_id)}
            except Exception:
                import urllib.parse
                decoded_id = urllib.parse.unquote(product_id)
                if "http" in decoded_id:
                    query_filter = {"product_url": decoded_id}
                else:
                    query_filter = {"$or": [{"product_id": product_id}, {"title": decoded_id}]}
        else:
            raise HTTPException(status_code=400, detail="Must provide product_id or title")

        product = await database.products.find_one(query_filter)
        if not product:
            # Fallback to case-insensitive partial match on title if exact match fails
            if title:
                product = await database.products.find_one({"title": {"$regex": re.escape(title), "$options": "i"}})
            if not product:
                raise HTTPException(status_code=404, detail="Product not found")

        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        raw_history: list = product.get("price_history", [])

        # Filter to requested window
        windowed = []
        for entry in raw_history:
            try:
                ts = entry.get("scraped_at", "")
                if isinstance(ts, str):
                    dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
                elif isinstance(ts, datetime):
                    dt = ts if ts.tzinfo else ts.replace(tzinfo=timezone.utc)
                else:
                    continue
                if dt >= cutoff:
                    windowed.append({"price": entry.get("price", 0), "date": dt.isoformat(), "platform": entry.get("platform", "Unknown")})
            except Exception:
                continue

        # Group by platform
        grouped: dict[str, list] = {}
        for entry in windowed:
            plat = entry["platform"]
            if plat not in grouped:
                grouped[plat] = []
            grouped[plat].append({"price": entry["price"], "date": entry["date"]})

        # Sort each platform's entries chronologically
        for plat in grouped:
            grouped[plat].sort(key=lambda x: x["date"])

        # Summary stats
        all_prices = [e["price"] for e in windowed if e["price"] > 0]
        current_price = product.get("current_price", 0) or 0

        summary = {}
        if all_prices:
            lowest = min(all_prices)
            highest = max(all_prices)
            avg = round(sum(all_prices) / len(all_prices), 2)
            drop_pct = round((highest - current_price) / highest * 100, 1) if highest > 0 else 0

            # Find lowest platform
            lowest_entry = min(windowed, key=lambda x: x["price"])
            summary = {
                "lowest_ever": lowest,
                "lowest_platform": lowest_entry["platform"],
                "highest_ever": highest,
                "average": avg,
                "price_drop_pct": drop_pct,
            }

        return {
            "product_id": product_id,
            "title": product.get("title", ""),
            "current_price": current_price,
            "history": grouped,
            "summary": summary,
            "platform_colors": PLATFORM_COLORS,
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[PriceHistory] Error for {product_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve price history")
