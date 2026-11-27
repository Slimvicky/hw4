"""Tools the chatbot can use. All are READ-ONLY lookups on the catalogue and inventory tables.

- No tool can change prices or stock, run its own SQL, or read the users table.
- Every call is a fresh database lookup (prices and stock are never remembered).
- Results say clearly whether a product doesn't exist, a size is sold out, or the
  database couldn't be reached.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from pydantic_ai import RunContext

import catalogue
from audit import audited
from catalogue import query_words
from database import DatabaseUnavailable
from models import (Alternative, AlternativesResult, PageContext, ProductDetails, ProductSummary, Recommendation,
                    RecommendationResult, SearchResult, SizeAvailability, StockCheck)

MAX_RESULTS_TO_AGENT = 12  # the AI sees at most this many products per search (cost); the page can show all


@dataclass
class ChatDeps:
    """Per-request information for the agent. Identity comes from the verified session, not the browser."""

    user_id: int | None = None
    first_name: str | None = None
    full_name: str | None = None
    email: str | None = None              # kept here for the code; never put into the AI's instructions
    page: PageContext = field(default_factory=PageContext)
    run_id: str | None = None            # links audit trail records for one customer message
    # filled in by tools during this turn
    seen_product_ids: set[str] = field(default_factory=set)
    last_search_ids: list[str] = field(default_factory=list)
    last_search_label: str = ""
    searched: bool = False
    turn_search_ids: list[str] = field(default_factory=list)   # all matches from every search this turn
    search_match_counts: list[int] = field(default_factory=list)
    tool_calls: list[str] = field(default_factory=list)

    @property
    def signed_in(self) -> bool:
        return self.user_id is not None


def _status(qty: int) -> str:
    return "sold_out" if qty <= 0 else "low_stock" if qty <= catalogue.LOW_STOCK else "in_stock"


def _sizes(p: dict) -> list[SizeAvailability]:
    return [SizeAvailability(size=s["size"], quantity=s["quantity"], status=_status(s["quantity"])) for s in p["sizes"]]


def _summary(p: dict) -> ProductSummary:
    return ProductSummary(
        product_id=p["product_id"], name=p["name"], category=p["category_name"], garment_type=p["garment_type"],
        colors=p["colors"], price=p["price"], short_description=p["short_description"],
        image_path=p["image_url"].removeprefix("/media/"), total_quantity=p["total_stock"],
        sizes_in_stock=p["sizes_in_stock"],
    )


def _norm_size(size: str | None) -> str | None:
    if not size:
        return None
    s = size.strip().upper().replace("EXTRA ", "X").replace("-", "")
    return {"SMALL": "S", "MEDIUM": "M", "MED": "M", "LARGE": "L", "XLARGE": "XL", "XXLARGE": "XXL",
            "XSMALL": "XS", "2XL": "XXL"}.get(s.replace(" ", ""), s)


async def search_products(
    ctx: RunContext[ChatDeps],
    query: str = "",
    category: str = "",
    color: str = "",
    max_price: float | None = None,
    min_price: float | None = None,
    size_in_stock: str = "",
    limit: int = 8,
) -> SearchResult:
    """Search the Campus Customs catalogue (live database). Use for any request to find, browse or recommend products.

    Args:
        query: Product words only, e.g. "dad", "Davenport", "Champion", "bulldog", "crest". Leave out words about the
            shopper or occasion ("student", "gift", "daughter") and words covered by other filters. "" = everything.
        category: One of: hoodies, sweatshirts (crewnecks), quarter-zips, jackets, t-shirts, long-sleeves. "" for any.
        color: One of: navy, blue, light blue, gray, white, black, red, green, gold, multicolor. "" for any.
            "blue" includes navy (Yale blue); "navy" is navy only; "light blue" excludes navy.
        max_price: Highest price in USD (inclusive), or null.
        min_price: Lowest price in USD (inclusive), or null.
        size_in_stock: Only products with this size in stock right now (XS, S, M, L, XL, XXL), or "". Use this for
            "do you have X in medium?" questions across several products, instead of checking stock one by one.
        limit: How many products to return to you (1-12). The website can still show all matches.
    """
    size = _norm_size(size_in_stock)
    label = ", ".join(x for x in [query, category, color, f"under ${max_price:g}" if max_price is not None else "",
                                  f"from ${min_price:g}" if min_price is not None else "",
                                  f"size {size} in stock" if size else ""] if x) or "all products"
    ctx.deps.tool_calls.append(f"search_products({label})")
    # At a Yale store "blue" usually means Yale blue (navy) too; "light blue"/"royal blue" mean the lighter family.
    col = color.strip().lower()
    colors = ["blue", "navy"] if col in {"blue", "yale blue"} else ["blue"] if col in {"light blue", "royal blue"} else [col]
    try:
        items = []
        for c in colors:
            for p in catalogue.list_products(q=query, category=category.strip().lower(), color=c,
                                             min_price=min_price, max_price=max_price):
                if p["product_id"] not in {x["product_id"] for x in items}:
                    items.append(p)
    except DatabaseUnavailable:
        return SearchResult(status="database_error", query_used=label, total_matches=0, products=[],
                            message="The product database could not be reached. Do not guess; tell the customer.")
    note = None
    if not items and query_words(query) and len(query_words(query)) > 1:
        # No product contains every word: fall back to products matching ANY of the words, best first.
        words = query_words(query)
        try:
            pool = catalogue.list_products(category=category.strip().lower(), color=color.strip().lower(),
                                           min_price=min_price, max_price=max_price)
        except DatabaseUnavailable:
            pool = []
        scored = [(sum(1 for w in words if catalogue._matches(p, w)), p) for p in pool]
        items = [p for n, p in sorted(scored, key=lambda x: -x[0]) if n > 0]
        if items:
            note = "No product matched every word, so these match some of the words. Say so if relevant."
    if size:
        items = [p for p in items if size in p["sizes_in_stock"]]
    ids = [p["product_id"] for p in items]
    ctx.deps.searched = True
    ctx.deps.last_search_ids = ids
    ctx.deps.search_match_counts.append(len(ids))
    ctx.deps.turn_search_ids += [i for i in ids if i not in ctx.deps.turn_search_ids]
    ctx.deps.last_search_label = label
    ctx.deps.seen_product_ids.update(ids)
    if not items:
        return SearchResult(status="no_matches", query_used=label, total_matches=0, products=[],
                            message="No products match. Say so honestly; you may suggest a broader search.")
    limit = max(1, min(MAX_RESULTS_TO_AGENT, limit))
    prices = [p["price"] for p in items]
    return SearchResult(status="ok", query_used=label, total_matches=len(items), price_min=min(prices),
                        price_max=max(prices), products=[_summary(p) for p in items[:limit]], message=note)


async def get_product_details(ctx: RunContext[ChatDeps], product_id: str) -> ProductDetails:
    """Get one product's full description, price, colors and live stock for every size.

    Args:
        product_id: The product_id from a search result or from the page the customer is viewing.
    """
    ctx.deps.tool_calls.append(f"get_product_details({product_id})")
    try:
        p = catalogue.get_product(product_id.strip())
    except DatabaseUnavailable:
        return ProductDetails(status="database_error", product_id=product_id,
                              message="The product database could not be reached. Do not guess.")
    if p is None:
        return ProductDetails(status="not_found", product_id=product_id,
                              message="No product with this id exists in the catalogue.")
    ctx.deps.seen_product_ids.add(p["product_id"])
    return ProductDetails(status="ok", product_id=p["product_id"], name=p["name"], garment_type=p["garment_type"],
                          description=p["description"], colors=p["colors"], price=p["price"],
                          image_path=p["image_url"].removeprefix("/media/"), sizes=_sizes(p),
                          total_quantity=p["total_stock"])


async def check_stock(ctx: RunContext[ChatDeps], product_id: str, size: str = "") -> StockCheck:
    """Check live stock for a product: one size (if given) and all sizes. Always use this before saying something is available.

    Args:
        product_id: The product to check.
        size: The size the customer asked about (XS, S, M, L, XL, XXL, or words like "medium"). "" for all sizes.
    """
    want = _norm_size(size)
    ctx.deps.tool_calls.append(f"check_stock({product_id}, {want or 'all sizes'})")
    try:
        p = catalogue.get_product(product_id.strip())
    except DatabaseUnavailable:
        return StockCheck(status="database_error", product_id=product_id, requested_size=want,
                          message="Stock could not be checked because the database is unavailable. Do not guess.")
    if p is None:
        return StockCheck(status="not_found", product_id=product_id, requested_size=want,
                          message="No product with this id exists.")
    ctx.deps.seen_product_ids.add(p["product_id"])
    sizes = _sizes(p)
    result = StockCheck(status="ok", product_id=p["product_id"], product_name=p["name"], requested_size=want,
                        sizes=sizes, available_sizes=[s.size for s in sizes if s.quantity > 0],
                        total_quantity=p["total_stock"])
    if want:
        match = next((s for s in sizes if s.size == want), None)
        if match is None:
            result.status = "size_not_offered"
            result.message = f"This product isn't offered in size {want}. Offered sizes: {[s.size for s in sizes]}."
        else:
            result.requested_size_available = match.quantity > 0
            result.requested_size_quantity = match.quantity
    return result


# ---------------------------------------------------------------------------
# Problem 9: personalized recommendations and alternatives
# ---------------------------------------------------------------------------

# Occasion / recipient words → product words that suit them. A transparent, simple rule set (no AI guessing).
OCCASION_HINTS = {
    "parent": ["mom", "dad", "family", "grandma", "grandpa"],
    "family": ["mom", "dad", "family", "aunt", "uncle", "grandma", "grandpa"],
    "mom": ["mom"], "mother": ["mom"], "dad": ["dad"], "father": ["dad"],
    "grandparent": ["grandma", "grandpa"], "grandma": ["grandma"], "grandpa": ["grandpa"],
    "alumni": ["college", "school", "crest", "vintage"], "alum": ["college", "school", "crest", "vintage"],
    "game": ["football", "sports", "harvard", "the game", "bulldogs"], "football": ["football", "the game"],
    "graduation": ["crest", "classic", "yale university", "champion", "premium", "brooks brothers"],
    "gift": ["champion", "premium", "brooks brothers", "crest", "classic"],
    "student": ["college", "tri-blend", "bulldog"], "winter": ["fleece", "jacket", "heavyweight", "hoodie"],
}


def _occasion_words(occasion: str) -> list[str]:
    words = []
    for w in occasion.lower().replace(",", " ").split():
        words += OCCASION_HINTS.get(w.rstrip("s"), OCCASION_HINTS.get(w, []))
    return list(dict.fromkeys(words))


def _color_list(color: str) -> list[str]:
    c = color.strip().lower()
    if not c:
        return []
    return ["blue", "navy"] if c in {"blue", "yale blue"} else ["blue"] if c in {"light blue", "royal blue"} else [c]


async def recommend_products(
    ctx: RunContext[ChatDeps],
    budget: float | None = None,
    size: str = "",
    category: str = "",
    color: str = "",
    occasion: str = "",
    limit: int = 3,
) -> RecommendationResult:
    """Recommend products for a customer's needs, like a sales associate. Use for "what should I get...",
    gift ideas, or any request with a budget/size/occasion. Every result is within budget and in stock in the size.

    Args:
        budget: Maximum price in USD (inclusive), or null if not stated. Never exceeded.
        size: Size the customer needs (XS, S, M, L, XL, XXL or words like "medium"), or "". Only products with
            that size in stock are returned.
        category: hoodies, sweatshirts, quarter-zips, jackets, t-shirts, long-sleeves, or "" for any.
        color: Preferred color (navy, blue, gray, white, black, red, green, gold), or "".
        occasion: Who it's for / what for, in a few words, e.g. "graduation gift daughter", "parent", "game day",
            "alumni", "student". Used to favour suitable designs.
        limit: How many recommendations (1-6, default 3).
    """
    want = _norm_size(size)
    crit = ", ".join(x for x in [f"budget ${budget:g}" if budget is not None else "", f"size {want}" if want else "",
                                 category, color, f"occasion: {occasion}" if occasion else ""] if x) or "no preferences"
    ctx.deps.tool_calls.append(f"recommend_products({crit})")
    try:
        pool = catalogue.list_products(category=category.strip().lower(), max_price=budget)
    except DatabaseUnavailable:
        return RecommendationResult(status="database_error", criteria=crit, total_candidates=0, recommendations=[],
                                    message="The product database could not be reached. Do not guess.")
    pool = [p for p in pool if p["total_stock"] > 0 and (not want or want in p["sizes_in_stock"])]
    relaxed: list[str] = []
    colors = _color_list(color)
    if colors:
        colored = [p for p in pool if set(colors) & set(p["color_families"])]
        if colored:
            pool = colored
        else:
            relaxed.append(f"no {color} options met the other requirements, so other colors are included")
    hints = _occasion_words(occasion)

    def score(p: dict) -> tuple[float, list[str]]:
        reasons, pts = [], 0.0
        if budget is not None:
            reasons.append(f"within your ${budget:g} budget ({'$%.2f' % p['price']})")
            pts += p["price"] / max(budget, 1)  # prefer using the budget well, not the cheapest item
        if want:
            q = next(s["quantity"] for s in p["sizes"] if s["size"] == want)
            reasons.append(f"size {want} in stock ({q})")
        if colors and set(colors) & set(p["color_families"]):
            reasons.append(f"in {', '.join(p['colors'])}")
        text = catalogue._haystack(p)
        matched = [h for h in hints if h in text]
        if matched:
            pts += 2 * len(matched)
            reasons.append(f"suits the occasion ({', '.join(matched[:3])})")
        pts += min(p["total_stock"], 60) / 120  # slight preference for well-stocked items
        return pts, reasons

    ranked = sorted(((score(p), p) for p in pool), key=lambda x: -x[0][0])
    limit = max(1, min(6, limit))
    if not category:  # offer variety: best item from each clothing type first, then the rest
        first, rest, seen_cats = [], [], set()
        for item in ranked:
            (first if item[1]["category"] not in seen_cats else rest).append(item)
            seen_cats.add(item[1]["category"])
        ranked = first + rest
    recs = [Recommendation(product=_summary(p), reasons=r,
                           size_quantity=next((s["quantity"] for s in p["sizes"] if s["size"] == want), None) if want else None)
            for (pts, r), p in ranked[:limit]]
    for r in recs:
        ctx.deps.seen_product_ids.add(r.product.product_id)
    ctx.deps.searched = True
    ctx.deps.search_match_counts.append(len(pool))
    if not recs:
        return RecommendationResult(status="no_matches", criteria=crit, total_candidates=0, recommendations=[],
                                    relaxed=relaxed, message="Nothing meets the budget/size/type. Say so honestly; "
                                    "you may ask whether the customer can adjust the budget or size.")
    return RecommendationResult(status="ok", criteria=crit, total_candidates=len(pool), recommendations=recs, relaxed=relaxed)


async def find_alternatives(ctx: RunContext[ChatDeps], product_id: str, size: str) -> AlternativesResult:
    """When a product is sold out in the customer's size, find up to 3 similar products that ARE in stock in that size
    (same clothing type first, then shared colors, similar design words and price). Use after a sold-out answer.

    Args:
        product_id: The product the customer wanted.
        size: The size they need (XS, S, M, L, XL, XXL or words like "medium").
    """
    want = _norm_size(size)
    ctx.deps.tool_calls.append(f"find_alternatives({product_id}, {want})")
    try:
        orig = catalogue.get_product(product_id.strip())
        pool = catalogue.list_products() if orig else []
    except DatabaseUnavailable:
        return AlternativesResult(status="database_error", original_product_id=product_id, requested_size=want,
                                  message="The database could not be reached. Do not guess.")
    if orig is None:
        return AlternativesResult(status="not_found", original_product_id=product_id, requested_size=want,
                                  message="No product with this id exists.")
    ctx.deps.seen_product_ids.add(orig["product_id"])
    oq = next((s["quantity"] for s in orig["sizes"] if s["size"] == want), 0)
    base = dict(original_product_id=orig["product_id"], original_name=orig["name"], requested_size=want,
                original_size_quantity=oq)
    if oq > 0:
        return AlternativesResult(status="original_available", **base,
                                  message=f"The original IS in stock in {want} ({oq}). Tell the customer.")
    stop = catalogue.STOP_WORDS | {"yale", "with", "front", "chest", "sleeve", "sleeves", "long", "short", "and"}
    owords = {w for w in catalogue.re.findall(r"[a-z]+", (orig["name"] + " " + orig["description"]).lower())
              if len(w) > 3 and w not in stop}
    cands = []
    for p in pool:
        if p["product_id"] == orig["product_id"] or want not in p["sizes_in_stock"]:
            continue
        sim, pts = [], 0.0
        if p["category"] == orig["category"]:
            pts += 5; sim.append(f"same type ({p['category_name'].lower()})")
        shared = set(p["color_families"]) & set(orig["color_families"])
        if shared:
            pts += 2; sim.append(f"shares {', '.join(sorted(shared))}")
        diff = abs(p["price"] - orig["price"])
        if diff <= 15:
            pts += 1.5 - diff / 15; sim.append("same price" if diff == 0 else f"price within ${diff:g}")
        words = owords & {w for w in catalogue.re.findall(r"[a-z]+", (p["name"] + " " + p["description"]).lower())}
        if words:
            pts += min(len(words), 4) * 0.5; sim.append(f"similar design ({', '.join(sorted(words)[:3])})")
        if p["category"] == orig["category"] and pts >= 6:  # must be genuinely similar, not just any product
            cands.append((pts, p, sim))
    cands.sort(key=lambda x: -x[0])
    alts = [Alternative(product=_summary(p), size_quantity=next(s["quantity"] for s in p["sizes"] if s["size"] == want),
                        similarity=sim) for _, p, sim in cands[:3]]
    for a in alts:
        ctx.deps.seen_product_ids.add(a.product.product_id)
    if not alts:
        return AlternativesResult(status="no_alternatives", **base,
                                  message="No sufficiently similar product is in stock in that size. Say so honestly.")
    return AlternativesResult(status="ok", **base, alternatives=alts)


# Every tool call is written to output/audit_trail.json (see audit.py).
AGENT_TOOLS = [audited(t) for t in (search_products, get_product_details, check_stock, recommend_products,
                                     find_alternatives)]
