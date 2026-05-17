"""
Query Optimizer — VogueVector Intelligence Layer
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Transforms vague / broad user search terms into optimised marketplace
search phrases before they reach the scrapers.

Pipeline:
  1. Normalise input (strip, lowercase, remove symbols)
  2. Detect category from keyword map
  3. Expand to 3-5 optimised search variants
  4. Return variants + metadata for the orchestrator

The orchestrator calls:
    result = optimize_query(user_query)
    # result.queries  → list[str]   (ordered by priority)
    # result.category → str
    # result.original → str

IMPORTANT: This module is PURE PYTHON — no scraper logic lives here.
           It must never import playwright, requests, or any I/O library.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from typing import Dict, List, Optional, Tuple

from loguru import logger

# ─────────────────────────────────────────────────────────────────────────────
# Data structures
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class OptimizedQuery:
    """Result returned by optimize_query()."""
    original:  str                    # raw user input
    queries:   List[str]              # ordered search variants (best first)
    category:  str                    # detected category label
    confidence: float                 # 0.0–1.0 category confidence
    synonyms:  List[str] = field(default_factory=list)  # matched synonym terms
    is_vague:  bool = False           # True if the input was too broad

    def primary(self) -> str:
        """The single best query to use when only one slot is available."""
        return self.queries[0] if self.queries else self.original


# ─────────────────────────────────────────────────────────────────────────────
# Master synonym / category map
# ─────────────────────────────────────────────────────────────────────────────
# Format:
#   "<canonical_key>": {
#       "category": "<human label>",
#       "triggers": [<words that fire this rule>],
#       "expansions": [<optimised search phrases>],
#   }
#
# Rules:
#   - triggers are matched as whole words (case-insensitive)
#   - expansions are returned as-is (already marketplace-ready)
#   - The first expansion is the "primary" (highest priority)

QUERY_MAP: Dict[str, Dict] = {
    # ── Audio ──────────────────────────────────────────────────────────────
    "headsets": {
        "category": "Audio",
        "triggers": ["headset", "headsets", "headphone", "headphones"],
        "expansions": [
            "bluetooth headset",
            "wireless headphones",
            "gaming headset",
            "over ear headphones",
            "noise cancelling headphones",
        ],
    },
    "earbuds": {
        "category": "Audio",
        "triggers": ["earbuds", "earbud", "earphones", "earphone", "tws", "airpods"],
        "expansions": [
            "wireless earbuds",
            "bluetooth earphones",
            "TWS earbuds",
            "boat earbuds",
            "noise earbuds",
        ],
    },
    "speakers": {
        "category": "Audio",
        "triggers": ["speaker", "speakers", "bluetooth speaker", "portable speaker"],
        "expansions": [
            "bluetooth speaker",
            "portable wireless speaker",
            "JBL bluetooth speaker",
            "home speaker",
        ],
    },

    # ── Beauty & Personal Care ─────────────────────────────────────────────
    "powder": {
        "category": "Beauty",
        "triggers": ["powder", "powders"],
        "expansions": [
            "face powder",
            "compact powder",
            "body powder talcum",
            "setting powder makeup",
            "BB powder foundation",
        ],
    },
    "hair_gel": {
        "category": "Hair Care",
        "triggers": ["hair gel", "hair gels", "gel hair", "styling gel"],
        "expansions": [
            "hair styling gel",
            "men hair gel",
            "strong hold hair gel",
            "gatsby hair gel",
            "brylcreem hair cream",
        ],
    },
    "shampoo": {
        "category": "Hair Care",
        "triggers": ["shampoo", "shampoos", "hair wash"],
        "expansions": [
            "anti dandruff shampoo",
            "hair fall shampoo",
            "herbal shampoo",
            "mamaearth shampoo",
        ],
    },
    "serum": {
        "category": "Skin Care",
        "triggers": ["serum", "serums", "face serum"],
        "expansions": [
            "niacinamide face serum",
            "vitamin C serum",
            "hyaluronic acid serum",
            "minimalist serum",
        ],
    },
    "moisturizer": {
        "category": "Skin Care",
        "triggers": ["moisturizer", "moisturiser", "moisturizers", "lotion", "cream"],
        "expansions": [
            "face moisturizer",
            "body lotion moisturizer",
            "spf moisturizer",
            "cetaphil moisturizer",
        ],
    },
    "lipstick": {
        "category": "Makeup",
        "triggers": ["lipstick", "lip color", "lip colour", "lip gloss", "lip balm"],
        "expansions": [
            "matte lipstick",
            "long lasting lipstick",
            "lakme lipstick",
            "lip gloss",
        ],
    },
    "perfume": {
        "category": "Fragrance",
        "triggers": ["perfume", "fragrance", "cologne", "deodorant", "deo"],
        "expansions": [
            "perfume for men",
            "perfume for women",
            "eau de parfum",
            "body deodorant spray",
        ],
    },
    "sunscreen": {
        "category": "Skin Care",
        "triggers": ["sunscreen", "sunblock", "spf", "sun protection"],
        "expansions": [
            "sunscreen SPF 50",
            "sunblock face cream",
            "minimalist sunscreen",
            "dot and key sunscreen",
        ],
    },
    "beauty_products": {
        "category": "Beauty",
        "triggers": ["beauty", "beauty products", "cosmetics", "makeup"],
        "expansions": [
            "face makeup kit",
            "beauty products women",
            "cosmetics set",
            "skincare combo",
            "makeup essentials",
        ],
    },

    # ── Footwear ───────────────────────────────────────────────────────────
    "shoes": {
        "category": "Footwear",
        "triggers": ["shoes", "shoe", "footwear", "sneakers", "sneaker"],
        "expansions": [
            "sports shoes men",
            "running shoes",
            "casual sneakers",
            "walking shoes",
            "nike adidas shoes",
        ],
    },
    "sandals": {
        "category": "Footwear",
        "triggers": ["sandals", "sandal", "slippers", "slipper", "flip flops", "chappal"],
        "expansions": [
            "sandals for men",
            "flat sandals women",
            "rubber slippers",
            "sports sandals",
        ],
    },
    "heels": {
        "category": "Footwear",
        "triggers": ["heels", "heel", "pumps", "stilettos", "block heels"],
        "expansions": [
            "high heels women",
            "block heels",
            "party heels",
            "wedge heels",
        ],
    },
    "boots": {
        "category": "Footwear",
        "triggers": ["boots", "boot", "ankle boots", "combat boots"],
        "expansions": [
            "ankle boots women",
            "leather boots men",
            "waterproof boots",
            "chelsea boots",
        ],
    },

    # ── Fashion ────────────────────────────────────────────────────────────
    "fashion": {
        "category": "Fashion",
        "triggers": ["fashion", "clothing", "clothes", "apparel", "outfit", "outfits", "wear"],
        "expansions": [
            "trending fashion wear",
            "casual wear men",
            "women western wear",
            "fashion clothing combo",
            "summer outfit collection",
        ],
    },
    "dress": {
        "category": "Women's Fashion",
        "triggers": ["dress", "dresses", "frock", "gown"],
        "expansions": [
            "women western dress",
            "floral midi dress",
            "party wear dress",
            "casual maxi dress",
        ],
    },
    "jeans": {
        "category": "Bottomwear",
        "triggers": ["jeans", "denim", "denims", "joggers", "trousers"],
        "expansions": [
            "slim fit jeans men",
            "skinny jeans women",
            "levi's jeans",
            "cargo joggers men",
        ],
    },
    "shirt": {
        "category": "Topwear",
        "triggers": ["shirt", "shirts", "formal shirt", "polo", "kurta"],
        "expansions": [
            "formal shirt men",
            "polo t-shirt men",
            "kurta men",
            "linen shirt",
        ],
    },
    "jacket": {
        "category": "Outerwear",
        "triggers": ["jacket", "jackets", "hoodie", "sweatshirt", "coat"],
        "expansions": [
            "bomber jacket men",
            "puffer jacket women",
            "hoodie oversized",
            "winter jacket",
        ],
    },

    # ── Watches ────────────────────────────────────────────────────────────
    "watches": {
        "category": "Watches",
        "triggers": ["watch", "watches", "smartwatch", "wristwatch", "timepiece"],
        "expansions": [
            "smart watch",
            "men analog watch",
            "women fashion watch",
            "titan watch",
            "samsung galaxy watch",
        ],
    },

    # ── Electronics & Gadgets ──────────────────────────────────────────────
    "electronics": {
        "category": "Electronics",
        "triggers": ["electronics", "gadgets", "gadget", "tech", "devices"],
        "expansions": [
            "electronics gadgets",
            "smart home devices",
            "portable electronics",
            "tech accessories",
            "bluetooth devices",
        ],
    },
    "mobile": {
        "category": "Mobile Phones",
        "triggers": ["mobile", "phone", "smartphone", "iphone", "android"],
        "expansions": [
            "smartphone under 20000",
            "android phone",
            "5G smartphone India",
            "samsung mobile",
        ],
    },
    "laptop": {
        "category": "Laptops",
        "triggers": ["laptop", "laptops", "notebook", "macbook"],
        "expansions": [
            "laptop under 50000",
            "gaming laptop",
            "ultrabook laptop",
            "HP dell laptop",
        ],
    },
    "tablet": {
        "category": "Tablets",
        "triggers": ["tablet", "tablets", "ipad"],
        "expansions": [
            "android tablet",
            "tablet under 15000",
            "samsung tab",
        ],
    },
    "charger": {
        "category": "Electronics",
        "triggers": ["charger", "charging", "power bank", "powerbank"],
        "expansions": [
            "fast charger",
            "USB C charger",
            "power bank 20000mah",
            "wireless charger",
        ],
    },
    "camera": {
        "category": "Cameras",
        "triggers": ["camera", "cameras", "dslr", "mirrorless"],
        "expansions": [
            "DSLR camera",
            "mirrorless camera",
            "digital camera",
            "action camera",
        ],
    },

    # ── Sports & Fitness ───────────────────────────────────────────────────
    "sports_accessories": {
        "category": "Sports",
        "triggers": ["sports", "sport", "fitness", "gym", "workout", "exercise", "athletic"],
        "expansions": [
            "sports accessories",
            "gym equipment fitness",
            "workout gear",
            "sports bag water bottle",
            "fitness tracker band",
        ],
    },
    "yoga": {
        "category": "Yoga & Fitness",
        "triggers": ["yoga", "yoga mat", "pilates"],
        "expansions": [
            "yoga mat non slip",
            "yoga accessories",
            "exercise mat",
        ],
    },
    "cricket": {
        "category": "Cricket",
        "triggers": ["cricket", "bat", "cricket bat", "cricket kit"],
        "expansions": [
            "cricket bat",
            "cricket kit set",
            "cricket gloves pads",
        ],
    },

    # ── Bags & Accessories ─────────────────────────────────────────────────
    "bags": {
        "category": "Bags",
        "triggers": ["bag", "bags", "handbag", "backpack", "tote", "sling"],
        "expansions": [
            "women handbag",
            "backpack laptop 15 inch",
            "sling crossbody bag",
            "leather tote bag",
        ],
    },
    "sunglasses": {
        "category": "Eyewear",
        "triggers": ["sunglasses", "sunglass", "shades", "eyewear", "spectacles"],
        "expansions": [
            "UV protection sunglasses",
            "polarized sunglasses",
            "aviator sunglasses men",
            "ray ban sunglasses",
        ],
    },
    "jewellery": {
        "category": "Jewellery",
        "triggers": ["jewellery", "jewelry", "necklace", "earrings", "bracelet", "ring"],
        "expansions": [
            "women fashion jewellery",
            "gold plated earrings",
            "statement necklace",
            "oxidised jewellery set",
        ],
    },
    "belt": {
        "category": "Accessories",
        "triggers": ["belt", "belts"],
        "expansions": [
            "leather belt men",
            "casual belt women",
            "formal belt",
        ],
    },
    "wallet": {
        "category": "Accessories",
        "triggers": ["wallet", "wallets", "purse", "cardholder"],
        "expansions": [
            "leather wallet men",
            "slim card wallet",
            "clutch purse women",
        ],
    },

    # ── Home & Kitchen ─────────────────────────────────────────────────────
    "home": {
        "category": "Home & Living",
        "triggers": ["home", "home decor", "furniture", "kitchen", "bedding"],
        "expansions": [
            "home decor items",
            "kitchen accessories",
            "bedroom bedding set",
            "decorative cushion cover",
        ],
    },
    "cookware": {
        "category": "Kitchen",
        "triggers": ["cookware", "pots", "pan", "utensils", "pressure cooker"],
        "expansions": [
            "non stick cookware",
            "pressure cooker",
            "kitchen utensils set",
            "frying pan",
        ],
    },
}

# ─────────────────────────────────────────────────────────────────────────────
# Normalisation helpers
# ─────────────────────────────────────────────────────────────────────────────

_SYMBOL_RE = re.compile(r"[^\w\s\-]", re.UNICODE)
_SPACE_RE  = re.compile(r"\s+")


def _normalise_text(text: str) -> str:
    """Lowercase, strip, remove non-word symbols, collapse whitespace."""
    # Normalise unicode (é → e)
    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode("ascii")
    text = text.lower().strip()
    text = _SYMBOL_RE.sub(" ", text)
    text = _SPACE_RE.sub(" ", text).strip()
    return text


def _is_vague(query: str) -> bool:
    """Heuristic: query is considered vague if it's a single short word."""
    words = query.strip().split()
    return len(words) == 1 and len(query.strip()) <= 12


# ─────────────────────────────────────────────────────────────────────────────
# Category detection
# ─────────────────────────────────────────────────────────────────────────────

def _detect_category(normalised: str) -> Tuple[Optional[str], float]:
    """
    Return (map_key, confidence) for the best matching QUERY_MAP entry.
    Confidence:
      1.0 = exact trigger match
      0.7 = partial word match (query contains trigger)
      0.0 = no match
    """
    best_key: Optional[str] = None
    best_conf = 0.0

    for key, info in QUERY_MAP.items():
        for trigger in info["triggers"]:
            trigger_norm = trigger.lower()

            # Exact whole-string match (e.g. "headsets")
            if normalised == trigger_norm:
                return key, 1.0

            # Query starts with trigger (e.g. "headsets under 1000")
            if normalised.startswith(trigger_norm + " ") or normalised.endswith(" " + trigger_norm):
                if 0.95 > best_conf:
                    best_key, best_conf = key, 0.95

            # Trigger appears as a whole word within query
            pattern = r"\b" + re.escape(trigger_norm) + r"\b"
            if re.search(pattern, normalised):
                if 0.85 > best_conf:
                    best_key, best_conf = key, 0.85

            # Substring match (looser)
            if trigger_norm in normalised:
                if 0.7 > best_conf:
                    best_key, best_conf = key, 0.7

    return best_key, best_conf


# ─────────────────────────────────────────────────────────────────────────────
# Relevance scoring
# ─────────────────────────────────────────────────────────────────────────────

def score_product_relevance(
    product: dict,
    original_query: str,
    optimized: OptimizedQuery,
) -> float:
    """
    Compute a relevance score [0.0, 1.0] for a product against the original
    query and the optimized context.

    Scoring breakdown:
      • Exact keyword match in title      → +0.40
      • Synonym / expansion match         → +0.25
      • Category label match              → +0.20
      • Title similarity (fuzzy)          → +0.15

    Used by the orchestrator to re-rank multi-query merged results.
    """
    title    = (product.get("title", "") or "").lower()
    category = (product.get("category", "") or "").lower()
    brand    = (product.get("brand", "") or "").lower()
    combined = f"{title} {brand}"

    score = 0.0

    # 1. Exact keyword match
    query_words = [w for w in original_query.lower().split() if len(w) >= 3]
    if query_words:
        matched = sum(1 for w in query_words if w in combined)
        score += 0.40 * (matched / len(query_words))

    # 2. Synonym / expansion match
    for syn in optimized.synonyms:
        for word in syn.lower().split():
            if len(word) >= 3 and word in combined:
                score += 0.25
                break

    # 3. Category match
    cat_label = optimized.category.lower()
    if cat_label and cat_label in category:
        score += 0.20
    elif cat_label and any(w in combined for w in cat_label.split()):
        score += 0.10

    # 4. Title fuzzy similarity (sequence matching)
    similarity = SequenceMatcher(None, original_query.lower(), title[:60]).ratio()
    score += 0.15 * similarity

    return round(min(score, 1.0), 4)


# ─────────────────────────────────────────────────────────────────────────────
# Main public API
# ─────────────────────────────────────────────────────────────────────────────

def optimize_query(user_query: str) -> OptimizedQuery:
    """
    Transform a raw user query into an OptimizedQuery result.

    Steps:
      1. Normalise input
      2. If specific enough (≥ 3 words or known phrase) → return minimal expansion
      3. Detect category via QUERY_MAP trigger matching
      4. Expand to 3-5 marketplace-optimised search variants
      5. Always include original query as a fallback variant

    Returns an OptimizedQuery whose `.queries` list is ordered best-first.
    """
    if not user_query or not user_query.strip():
        return OptimizedQuery(
            original="",
            queries=["trending products"],
            category="General",
            confidence=0.0,
            is_vague=True,
        )

    original = user_query.strip()
    norm     = _normalise_text(original)
    vague    = _is_vague(norm)

    # ── Detect category ───────────────────────────────────────────────────
    map_key, confidence = _detect_category(norm)

    if map_key and confidence >= 0.7:
        info       = QUERY_MAP[map_key]
        category   = info["category"]
        expansions = info["expansions"]          # already ranked best-first
        synonyms   = expansions[:]               # all expansions are synonyms

        if vague:
            # For vague single-word queries use all expansions (max 5)
            queries = expansions[:5]
        else:
            # For specific queries: prepend original, then top expansions
            queries = [original] + expansions[:3]

        # Always ensure original is available as last-resort fallback
        if original.lower() not in [q.lower() for q in queries]:
            queries.append(original)

        logger.info(
            f"[QueryOptimizer] '{original}' → category='{category}' "
            f"confidence={confidence:.2f} variants={queries[:3]}"
        )
        return OptimizedQuery(
            original=original,
            queries=queries[:5],               # hard cap at 5
            category=category,
            confidence=confidence,
            synonyms=synonyms,
            is_vague=vague,
        )

    # ── No category match — pass through with light normalisation ─────────
    # Still return the original query + a couple of generic expansions
    logger.info(
        f"[QueryOptimizer] '{original}' → no category match "
        f"(confidence={confidence:.2f}), passing through as-is"
    )
    return OptimizedQuery(
        original=original,
        queries=[original, f"{original} online India", f"buy {original}"],
        category="General",
        confidence=0.0,
        synonyms=[],
        is_vague=vague,
    )


# ─────────────────────────────────────────────────────────────────────────────
# Retry / fallback strategy
# ─────────────────────────────────────────────────────────────────────────────

def build_retry_queries(user_query: str, attempt: int = 1) -> List[str]:
    """
    Generate fallback search terms when initial results are poor.

    attempt=1 → broader category phrases
    attempt=2 → synonym-only terms
    attempt=3 → brand-focused terms
    attempt=4 → generic marketplace phrase

    Called by orchestrator when product count < threshold after first pass.
    """
    norm = _normalise_text(user_query)
    map_key, _ = _detect_category(norm)

    if attempt == 1:
        # Broader category variant
        if map_key:
            info = QUERY_MAP[map_key]
            return [info["expansions"][-1]]          # last = most generic
        return [f"popular {norm}"]

    elif attempt == 2:
        # All synonyms
        if map_key:
            return QUERY_MAP[map_key]["expansions"]
        return [f"{norm} best buy", f"{norm} top rated"]

    elif attempt == 3:
        # Brand-focused
        top_brands = ["boat", "noise", "samsung", "nike", "adidas", "puma",
                       "titan", "fossil", "lakme", "mamaearth", "minimalist"]
        if map_key:
            category = QUERY_MAP[map_key]["category"]
            return [f"{b} {category.lower()}" for b in top_brands[:3]]
        return [f"top brand {norm}"]

    else:
        # Generic marketplace phrase
        return [f"best {norm} India", f"{norm} buy online"]


# ─────────────────────────────────────────────────────────────────────────────
# Dedup helper: merge multi-query results
# ─────────────────────────────────────────────────────────────────────────────

def merge_and_rank(
    results_per_query: Dict[str, List[dict]],
    original_query: str,
    optimized: OptimizedQuery,
    top_n: int = 60,
) -> List[dict]:
    """
    Merge products returned from multiple optimised query runs.

    1. Deduplicate by (title_normalized, brand)
    2. Score each product for relevance
    3. Sort: (relevance_score DESC, aiScore DESC, price ASC)
    4. Return top_n

    This is called from the orchestrator after collecting results for each
    query variant. The orchestrator still performs its own final dedup;
    this merge is a pre-filter to cap volume before that step.
    """
    seen_keys: Dict[str, dict] = {}

    for _query, products in results_per_query.items():
        for p in products:
            title = (p.get("title") or "").lower().strip()
            brand = (p.get("brand") or "").lower().strip()
            key   = f"{title[:60]}|{brand}"

            if key not in seen_keys:
                p["_relevance"] = score_product_relevance(p, original_query, optimized)
                seen_keys[key]  = p
            else:
                # Already seen — update relevance if higher
                existing = seen_keys[key]
                new_rel  = score_product_relevance(p, original_query, optimized)
                if new_rel > existing.get("_relevance", 0):
                    existing["_relevance"] = new_rel

    combined = list(seen_keys.values())
    combined.sort(
        key=lambda x: (
            -x.get("_relevance", 0),
            -(x.get("aiScore", 0) or 0),
            x.get("price", 999999) or 999999,
        )
    )
    return combined[:top_n]
