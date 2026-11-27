"""Product and inventory queries (catalogue + inventory tables).

Everything returned comes from data/campus_customs.db. The only things added by
code are groupings that make browsing easier (category and color family), which
are derived from the database fields, never invented.
"""

from __future__ import annotations

import json
import re

from database import read_db

SIZE_ORDER = ["XS", "S", "M", "L", "XL", "XXL"]
LOW_STOCK = 3  # "only a few left" threshold

# Group the 22 different garment_type labels into shopper-friendly categories.
CATEGORIES = [
    ("hoodies", "Hoodies", ("hood",)),
    ("quarter-zips", "Quarter-Zips", ("quarter-zip",)),
    ("jackets", "Jackets & Fleece", ("jacket", "fleece")),
    ("sweatshirts", "Crewnecks & Sweatshirts", ("crewneck", "sweatshirt", "mockneck")),
    ("long-sleeves", "Long Sleeves", ("long-sleeve",)),
    ("t-shirts", "T-Shirts", ("t-shirt",)),
]
CATEGORY_NAMES = {slug: name for slug, name, _ in CATEGORIES}

# Group color names into families ("navy" and "navy blue" are the same to a shopper).
COLOR_FAMILIES = [
    ("navy", "Navy", ("navy",)),
    ("blue", "Blue", ("royal blue", "light blue", "blue")),
    ("gray", "Gray", ("gray", "grey", "charcoal")),
    ("white", "White & Cream", ("white", "cream", "ivory")),
    ("black", "Black", ("black",)),
    ("red", "Red & Coral", ("red", "coral")),
    ("green", "Green", ("green",)),
    ("gold", "Yellow & Gold", ("yellow", "gold")),
    ("multicolor", "Multicolor", ("multicolor",)),
]
COLOR_NAMES = {slug: name for slug, name, _ in COLOR_FAMILIES}

SYNONYMS = {"grey": "gray", "tee": "t-shirt", "tees": "t-shirt", "shirt": "shirt", "hoody": "hoodie",
            "sweater": "sweatshirt", "crew": "crewneck", "quarterzip": "quarter-zip", "1/4": "quarter-zip"}


def category_of(garment_type: str) -> str:
    g = garment_type.lower()
    for slug, _, words in CATEGORIES:
        if any(w in g for w in words):
            return slug
    return "other"


def color_families(colors: list[str], description: str) -> tuple[list[str], bool]:
    """Families from the listed colors; if none are listed, from color words in the description."""
    def families(texts: list[str]) -> list[str]:
        found = []
        for slug, _, words in COLOR_FAMILIES:
            for t in texts:
                t = t.lower()
                if slug == "blue":
                    t = re.sub(r"navy(\s+blue)?", " ", t)  # "navy blue" is Navy, not Blue
                if any(re.search(rf"\b{re.escape(w)}\b", t) for w in words):
                    found.append(slug)
                    break
        return found

    if colors:
        return families(colors), False
    return families([description]), True


def image_url(image_file_path: str) -> str:
    # products/xyz.jpg -> /media/products/xyz.jpg (served by main.py)
    return "/media/" + image_file_path.lstrip("/")


def short_description(text: str, limit: int = 110) -> str:
    if len(text) <= limit:
        return text
    cut = text[:limit].rsplit(" ", 1)[0].rstrip(",;:")
    return cut + "…"


# 3 products in the course database have an internal placeholder instead of a description.
STUB_DESCRIPTION = re.compile(r"filename-based stub|vision blocked", re.I)


def _product(row, stock: dict[str, int]) -> dict:
    colors = json.loads(row["colors"] or "[]")
    tags = json.loads(row["search_tags"] or "[]")
    families, from_description = color_families(colors, "" if STUB_DESCRIPTION.search(row["description"]) else row["description"])
    sizes = [{"size": s, "quantity": stock[s], "in_stock": stock[s] > 0, "low_stock": 0 < stock[s] <= LOW_STOCK}
             for s in sorted(stock, key=lambda s: SIZE_ORDER.index(s) if s in SIZE_ORDER else 99)]
    cat = category_of(row["garment_type"])
    missing_description = bool(STUB_DESCRIPTION.search(row["description"]))
    description = "Full description coming soon." if missing_description else row["description"]
    return {
        "product_id": row["product_id"],
        "name": row["name"],
        "garment_type": row["garment_type"],
        "category": cat,
        "category_name": CATEGORY_NAMES.get(cat, "Other"),
        "description": description,
        "short_description": short_description(description),
        "description_missing": missing_description,
        "colors": colors,
        "color_families": families,
        "colors_from_description": from_description,
        "search_tags": tags,
        "price": round(float(row["price"]), 2),
        "image_url": image_url(row["image_file_path"]),
        "sizes": sizes,
        "total_stock": sum(stock.values()),
        "sizes_in_stock": [s["size"] for s in sizes if s["in_stock"]],
    }


def _load_all() -> list[dict]:
    with read_db() as db:
        rows = db.execute("SELECT * FROM catalogue ORDER BY name").fetchall()
        stock: dict[str, dict[str, int]] = {}
        for r in db.execute("SELECT product_id, size, quantity FROM inventory"):
            stock.setdefault(r["product_id"], {})[r["size"]] = int(r["quantity"])
    return [_product(r, stock.get(r["product_id"], {})) for r in rows]


def _haystack(p: dict) -> str:
    return " ".join([p["name"], p["garment_type"], p["category_name"], p["description"],
                     " ".join(p["colors"]), " ".join(p["search_tags"])]).lower()


# Words that describe the shopper or the occasion rather than the product. They would wrongly
# filter everything out ("Yale student" matches no product text), so they are ignored in searches.
STOP_WORDS = {"yale", "the", "a", "an", "and", "for", "in", "of", "with", "my", "me", "i", "something", "some", "any",
              "student", "students", "parent", "parents", "mom", "mother", "father", "daughter", "son", "kid", "kids",
              "child", "gift", "gifts", "present", "graduation", "grad", "budget", "cheap", "affordable", "nice",
              "good", "item", "items", "merch", "merchandise", "apparel", "clothing", "clothes", "under", "less",
              "than", "price", "show", "find", "looking", "want", "need", "available", "stock", "size", "sizes"}


def query_words(query: str) -> list[str]:
    return [SYNONYMS.get(w, w) for w in re.findall(r"[a-z0-9/\-]+", query.lower()) if w not in STOP_WORDS]


def _matches(p: dict, query: str) -> bool:
    text = _haystack(p)
    for word in query_words(query):
        variants = {word, word.rstrip("s")}
        if word in {"sweatshirt", "sweatshirts"}:
            variants |= {"crewneck", "hoodie", "hooded", "quarter-zip"}
        # match at the start of a word ("hood" matches "hoodie", but "hat" does not match "that")
        if not any(v and re.search(r"(?<![a-z0-9])" + re.escape(v), text) for v in variants):
            return False
    return True


def list_products(q: str = "", category: str = "", color: str = "", min_price: float | None = None,
                  max_price: float | None = None, in_stock: bool = False, sort: str = "featured",
                  size: str = "") -> list[dict]:
    items = _load_all()
    if q.strip():
        items = [p for p in items if _matches(p, q)]
    if category:
        items = [p for p in items if p["category"] == category]
    if color:
        items = [p for p in items if color in p["color_families"]]
    if min_price is not None:
        items = [p for p in items if p["price"] >= min_price]
    if max_price is not None:
        items = [p for p in items if p["price"] <= max_price]
    if in_stock:
        items = [p for p in items if p["total_stock"] > 0]
    if size:
        items = [p for p in items if size.upper() in p["sizes_in_stock"]]  # that size is in stock
    if sort == "price-asc":
        items.sort(key=lambda p: (p["price"], p["name"]))
    elif sort == "price-desc":
        items.sort(key=lambda p: (-p["price"], p["name"]))
    elif sort == "name":
        items.sort(key=lambda p: p["name"])
    return items


def get_product(product_id: str) -> dict | None:
    with read_db() as db:
        row = db.execute("SELECT * FROM catalogue WHERE product_id = ?", (product_id,)).fetchone()
        if row is None:
            return None
        stock = {r["size"]: int(r["quantity"]) for r in
                 db.execute("SELECT size, quantity FROM inventory WHERE product_id = ?", (product_id,))}
    return _product(row, stock)


def filters() -> dict:
    items = _load_all()
    cats = {}
    for p in items:
        cats.setdefault(p["category"], {"slug": p["category"], "name": p["category_name"], "count": 0,
                                        "image_url": p["image_url"]})["count"] += 1
    colors = {slug: {"slug": slug, "name": name, "count": 0} for slug, name, _ in COLOR_FAMILIES}
    for p in items:
        for f in p["color_families"]:
            colors[f]["count"] += 1
    prices = [p["price"] for p in items]
    order = [slug for slug, _, _ in CATEGORIES] + ["other"]
    return {
        "categories": sorted(cats.values(), key=lambda c: order.index(c["slug"])),
        "colors": [c for c in colors.values() if c["count"]],
        "price_min": min(prices) if prices else 0,
        "price_max": max(prices) if prices else 0,
        "product_count": len(items),
    }


# Hand-picked for the home page; only shown if they exist in the database.
FEATURED_IDS = ["champion-reverse-weave-crewneck", "yale-dad-hoodie", "davenport-college-crewneck",
                "brooks-brothers-double-knit-full-zip-hoodie-yale", "2025-yale-vs-harvard-t-shirt",
                "district-vit-hoodie-vintage-bulldog", "school-of-medicine-1-4-zip", "boola-boola-t-shirt"]


def featured() -> list[dict]:
    by_id = {p["product_id"]: p for p in _load_all()}
    return [by_id[i] for i in FEATURED_IDS if i in by_id]


# ---------------------------------------------------------------------------
# Curated collections (Problem 10): rule-based groups of REAL catalogue products
# ---------------------------------------------------------------------------

SPORT_WORDS = ["football", "the game", "harvard", "baseball", "hockey", "lacrosse", "soccer", "basketball", "tennis",
               "golf", "sailing", "fencing", "swimming", "diving", "track", "volleyball", "crew left", "squash",
               "athletic", "sports", "game day", "rivalry"]
FAMILY_WORDS = ["dad", "mom", "grandma", "grandpa", "aunt", "uncle", "family", "sister", "brother"]
PREMIUM_WORDS = ["champion", "brooks brothers", "hype and vice", "heavyweight", "premium", "bomber"]


def _has(p: dict, words: list[str]) -> bool:
    text = _haystack(p)
    return any(re.search(r"(?<![a-z])" + re.escape(w), text) for w in words)


COLLECTIONS = {
    "campus-essentials": {
        "name": "Campus Essentials",
        "tagline": "The hoodies and crewnecks you'll live in, from first class to late-night library runs.",
        "rule": lambda p: p["category"] in {"hoodies", "sweatshirts"} and not _has(p, SPORT_WORDS + FAMILY_WORDS),
    },
    "everyday-classics": {
        "name": "Everyday Classics",
        "tagline": "Easy tees, quarter-zips and long sleeves with timeless Yale details.",
        "rule": lambda p: p["category"] in {"t-shirts", "quarter-zips", "long-sleeves"} and not _has(p, SPORT_WORDS + FAMILY_WORDS),
    },
    "game-day": {
        "name": "Game Day Favorites",
        "tagline": "Bulldog spirit for the stands: team sports, The Game and everything in between.",
        "rule": lambda p: _has(p, SPORT_WORDS),
    },
    "gifts": {
        "name": "Gifts for Yale Lovers",
        "tagline": "Family pride pieces and elevated classics for the people who cheer you on.",
        "rule": lambda p: _has(p, FAMILY_WORDS + PREMIUM_WORDS) or p["category"] == "jackets",
    },
}


def collection_items(slug: str) -> list[dict]:
    c = COLLECTIONS.get(slug)
    if not c:
        return []
    items = [p for p in _load_all() if c["rule"](p)]
    # family designs lead the gift edit; then best-stocked first; placeholder descriptions last
    items.sort(key=lambda p: (p["description_missing"], -(slug == "gifts" and _has(p, FAMILY_WORDS)),
                              -(p["total_stock"] > 0), -len(p["sizes_in_stock"]), p["name"]))
    return items


def collections_overview(preview: int = 4) -> list[dict]:
    out = []
    for slug, c in COLLECTIONS.items():
        items = collection_items(slug)
        out.append({"slug": slug, "name": c["name"], "tagline": c["tagline"], "count": len(items),
                    "products": items[:preview]})
    return out
