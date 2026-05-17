"""
Search API — VogueVector
━━━━━━━━━━━━━━━━━━━━━━━━
GET /api/v1/search?q=...&sort=...&max_price=...&min_rating=...&min_discount=...

Returns:
{
  "status": "success",
  "query": str,
  "total": int,
  "results": [...],
  "filters": { brands, platforms, categories, price_range, max_discount }
}

IMPORTANT: Filter metadata is computed from the UNFILTERED cache so that
sidebar options remain stable when a filter is active.
"""
from fastapi import APIRouter, Request, Query, HTTPException
from app.services.scrapers.orchestrator import run_all_scrapers
from typing import Optional
from loguru import logger
import time

router = APIRouter()


@router.get("/")
async def search_across_platforms(
    request: Request,
    query: str = Query(..., min_length=1, max_length=200, description="Search query or product URL"),
    brand:        Optional[str]   = Query(None),
    platform:     Optional[str]   = Query(None),
    min_price:    Optional[float] = Query(None, ge=0),
    max_price:    Optional[float] = Query(None, ge=0),
    category:     Optional[str]   = Query(None),
    min_rating:   Optional[float] = Query(None, ge=0, le=5),
    min_discount: Optional[float] = Query(None, ge=0, le=100),
    sort_by:      Optional[str]   = Query("lowest_price"),
    in_stock:     Optional[bool]  = Query(None),
    fast_delivery: Optional[bool] = Query(None),
    has_coupon:   Optional[bool]  = Query(None),
    page:         int             = Query(1, ge=1),
    page_size:    int             = Query(24, ge=1, le=50),
):
    try:
        from app.services.scrapers.url_parser import extract_title_from_url
        from app.services.cache_service import redis_cache

        search_query = query.strip()

        # URL mode — extract product title first
        if search_query.startswith("http://") or search_query.startswith("https://"):
            logger.info(f"URL detected, extracting product title: {search_query}")
            search_query = await extract_title_from_url(search_query)
            logger.info(f"Extracted title: {search_query}")

        # Build filters dict for cache key disambiguation
        active_filters = {
            "brand": brand, "platform": platform,
            "min_price": min_price, "max_price": max_price,
            "category": category, "min_rating": min_rating,
            "min_discount": min_discount,
        }

        # ── Cache lookup ──────────────────────────────────────────────────────
        all_products = None
        cache_key    = search_query.lower()
        wall_start   = time.perf_counter()
        try:
            all_products = await redis_cache.get_cached_search(cache_key)
            if all_products:
                logger.info(f"[Cache HIT] '{cache_key}' → {len(all_products)} products")
        except Exception as cache_err:
            logger.warning(f"[Cache READ error]: {cache_err}")

        if not all_products:
            logger.info(f"[Cache MISS] Scraping live data for '{search_query}'")
            all_products = await run_all_scrapers(search_query)
            scrape_elapsed = round(time.perf_counter() - wall_start, 2)
            logger.info(f"[Search] Full scrape completed in {scrape_elapsed}s for '{search_query}'")
            try:
                await redis_cache.set_cached_search(cache_key, all_products, expire=1200)
            except Exception as cache_err:
                logger.warning(f"[Cache WRITE error]: {cache_err}")

        # ── Compute filter metadata from UNFILTERED set ──────────────────────
        # This ensures sidebar options stay stable even when a filter is active
        all_brands_meta     = sorted({p.get("brand", "")    for p in all_products if p.get("brand")})
        all_platforms_meta  = sorted({p.get("platform", "") for p in all_products if p.get("platform")})

        # Deduplicate categories by lowercase key, keep first-seen casing (title-cased)
        _cat_seen: dict = {}
        for p in all_products:
            raw_cat = (p.get("category") or "").strip()
            if raw_cat:
                key = raw_cat.lower()
                if key not in _cat_seen:
                    _cat_seen[key] = raw_cat.title()  # human-readable
        all_categories_meta = sorted(_cat_seen.values())

        all_prices          = [p.get("price", 0) or 0 for p in all_products]
        price_range_meta    = {
            "min": int(min(all_prices, default=0)),
            "max": int(max(all_prices, default=100000)),
        }
        max_disc_meta = max((p.get("discount", 0) or 0 for p in all_products), default=0)

        # ── Apply Filters ────────────────────────────────────────────────────
        filtered = list(all_products)  # shallow copy

        if brand and brand.lower() not in ("all", ""):
            filtered = [
                p for p in filtered
                if (p.get("brand", "") or "").lower() == brand.lower()
            ]

        if platform and platform.lower() not in ("all", ""):
            filtered = [
                p for p in filtered
                if (p.get("platform", "") or "").lower() == platform.lower()
            ]

        if category and category.lower() not in ("all", ""):
            # Case-insensitive match — handles iPhone vs iphone vs IPHONE
            cat_lower = category.lower()
            filtered = [
                p for p in filtered
                if (p.get("category", "") or "").lower() == cat_lower
            ]

        if min_price is not None:
            filtered = [p for p in filtered if (p.get("price", 0) or 0) >= min_price]

        if max_price is not None:
            filtered = [p for p in filtered if (p.get("price", 0) or 0) <= max_price]

        if min_rating is not None:
            filtered = [p for p in filtered if (p.get("rating", 0) or 0) >= min_rating]

        if min_discount is not None:
            filtered = [p for p in filtered if (p.get("discount", 0) or 0) >= min_discount]

        if in_stock:
            filtered = [p for p in filtered if p.get("inStock") is not False]

        if fast_delivery:
            filtered = [p for p in filtered if (p.get("deliveryDays", 99) or 99) <= 2]

        if has_coupon:
            filtered = [p for p in filtered if p.get("hasCoupon")]

        # ── Sorting ───────────────────────────────────────────────────────────
        sort_map = {
            "highest_ai_score": (lambda p: p.get("aiScore", 0) or 0,       True),
            "ai_score":         (lambda p: p.get("aiScore", 0) or 0,       True),
            "lowest_price":     (lambda p: p.get("price", 999999) or 999999, False),
            "price_asc":        (lambda p: p.get("price", 999999) or 999999, False),
            "price_desc":       (lambda p: p.get("price", 0) or 0,         True),
            "highest_discount": (lambda p: p.get("discount", 0) or 0,      True),
            "discount":         (lambda p: p.get("discount", 0) or 0,      True),
            "rating":           (lambda p: p.get("rating", 0) or 0,        True),
            "reviews":          (lambda p: p.get("reviews", 0) or 0,       True),
            "delivery":         (lambda p: p.get("deliveryDays", 99) or 99, False),
        }
        key_fn, reverse = sort_map.get(sort_by, sort_map["lowest_price"])
        filtered.sort(key=key_fn, reverse=reverse)

        # ── Pagination ────────────────────────────────────────────────────────
        total     = len(filtered)
        start     = (page - 1) * page_size
        paginated = filtered[start: start + page_size]

        return {
            "status":    "success",
            "query":     query,
            "total":     total,
            "page":      page,
            "page_size": page_size,
            "results":   paginated,
            "data":      paginated,  # backward compat
            "filters": {
                "brands":      all_brands_meta,
                "platforms":   all_platforms_meta,
                "categories":  all_categories_meta,
                "price_range": price_range_meta,
                "max_discount": max_disc_meta,
            },
        }

    except Exception as e:
        import traceback
        traceback.print_exc()
        logger.error(f"[Search] Unhandled error: {e}")
        return {"status": "error", "message": str(e), "data": [], "results": []}


@router.get("/trending")
async def get_trending():
    trending = [
        {"name": "Nike Air Max",   "category": "Shoes",       "searches": 45200, "trend": "+12%", "image": "https://images.unsplash.com/photo-1542291026-7eec264c27ff?w=400&q=80"},
        {"name": "Smart Watches",  "category": "Electronics", "searches": 38700, "trend": "+8%",  "image": "https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=400&q=80"},
        {"name": "Puma Jacket",    "category": "Clothing",    "searches": 29100, "trend": "+23%", "image": "https://images.unsplash.com/photo-1554568218-0f1715e72254?w=400&q=80"},
        {"name": "Leather Bag",    "category": "Accessories", "searches": 21400, "trend": "+5%",  "image": "https://images.unsplash.com/photo-1584916201218-f4242ceb4809?w=400&q=80"},
        {"name": "Adidas Running", "category": "Shoes",       "searches": 19800, "trend": "+15%", "image": "https://images.unsplash.com/photo-1608231387042-66d1773070a5?w=400&q=80"},
        {"name": "Winter Jackets", "category": "Clothing",    "searches": 17500, "trend": "+31%", "image": "https://images.unsplash.com/photo-1591047139829-d91aecb6caea?w=400&q=80"},
        {"name": "Levi's Jeans",   "category": "Jeans",       "searches": 14200, "trend": "+9%",  "image": "https://images.unsplash.com/photo-1542272604-787c3835535d?w=400&q=80"},
        {"name": "Ray-Ban Shades", "category": "Eyewear",     "searches": 12800, "trend": "+18%", "image": "https://images.unsplash.com/photo-1511499767150-a48a237f0083?w=400&q=80"},
    ]
    return {"status": "success", "data": trending}


@router.get("/suggestions")
async def get_search_suggestions(q: str = Query(..., min_length=1, max_length=100)):
    bank = [
        # Footwear
        "Nike Air Max 270", "Nike Air Force 1 white", "Nike Dri-FIT running shoes",
        "Adidas Ultraboost 22", "Adidas Stan Smith original", "Adidas Originals NMD",
        "Puma Suede Classic sneakers", "Puma RS-X bold", "Puma Softride running",
        "Skechers Go Walk", "New Balance 574", "Reebok Classic leather",
        # Clothing
        "black dress women", "floral midi dress", "slim fit jeans men",
        "polo t-shirt men", "formal shirt men", "bomber jacket", "puffer jacket women",
        "kurta set women", "linen shirt summer men", "hoodie oversized",
        "cargo pants men", "co-ord set women", "ethnic wear men",
        # Accessories
        "leather handbag women", "backpack laptop 15 inch", "crossbody bag",
        "Ray-Ban polarized sunglasses", "Fossil smartwatch", "boAt earbuds",
        "Titan watch men", "Calvin Klein belt men",
        # Electronics & Wearables
        "Samsung Galaxy Watch 6", "Apple Watch Series 9", "boAt Airdopes 141",
        "Noise ColorFit Pro 4", "Amazfit GTS 4", "JBL speaker Bluetooth",
        # Beauty & Grooming
        "Minimalist niacinamide serum", "Mamaearth face wash", "Beardo beard oil men",
        "perfume under 500 India", "Lakme lipstick", "Plum vitamin C serum",
        # Trending
        "Levi's 511 slim jeans", "H&M basic t-shirt pack", "Zara oversized blazer",
        "Allen Solly formal trousers", "Peter England shirt", "Van Heusen polo",
    ]
    q_lower = q.lower()
    matched = [s for s in bank if q_lower in s.lower()][:8]
    return {"status": "success", "suggestions": matched}


@router.get("/status/{task_id}")
async def get_search_status(task_id: str, query: str = None):
    return {"status": "processing", "task_id": task_id}


@router.get("/perf")
async def get_performance_stats():
    """
    Performance diagnostics — returns cache hit rate & Redis health.
    Useful for monitoring search speed improvements.
    """
    from app.services.cache_service import redis_cache
    stats = await redis_cache.get_stats()
    return {
        "status": "ok",
        "cache": stats,
        "config": {
            "scraper_timeout_secs": 30,
            "cache_ttl_fresh_secs": 1200,
            "cache_ttl_prewarm_secs": 1800,
            "max_items_per_scraper": 12,
        },
    }
