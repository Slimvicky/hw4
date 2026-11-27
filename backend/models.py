"""Pydantic models: what the chatbot receives, what its tools return, and what the website gets back.

Everything the website shows about a product (name, price, image, stock) is filled in
by code from the database. The AI only chooses WHICH products to show, by product_id.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

# ---------------------------------------------------------------------------
# Website → backend
# ---------------------------------------------------------------------------


class PageContext(BaseModel):
    """What the customer is looking at when they send a message (Problem 8)."""

    page: Literal["home", "products", "product", "about", "login", "register", "account", "other"] = "other"
    path: str = Field(default="/", max_length=200)
    product_id: str | None = Field(default=None, max_length=120, description="Set when viewing one product's page.")


class ChatRequest(BaseModel):
    """One customer message. The customer's identity comes from the session cookie, never from this body."""

    message: str = Field(min_length=1, max_length=1000)
    context: PageContext = Field(default_factory=PageContext)


# ---------------------------------------------------------------------------
# Tool results (database → agent)
# ---------------------------------------------------------------------------

StockStatus = Literal["in_stock", "low_stock", "sold_out"]


class SizeAvailability(BaseModel):
    size: str = Field(description="inventory.size, e.g. 'M'.")
    quantity: int = Field(description="inventory.quantity: units in stock right now.")
    status: StockStatus = Field(description="Added field: in_stock (>3), low_stock (1-3) or sold_out (0).")


class ProductSummary(BaseModel):
    """A product as found by a search."""

    product_id: str = Field(description="catalogue.product_id")
    name: str = Field(description="catalogue.name")
    category: str = Field(description="Added field: shopper-friendly group derived from catalogue.garment_type.")
    garment_type: str = Field(description="catalogue.garment_type")
    colors: list[str] = Field(description="catalogue.colors: every color visible on this one item (body + lettering/trim), NOT alternative color options.")
    price: float = Field(description="catalogue.price (USD)")
    short_description: str = Field(description="First part of catalogue.description.")
    image_path: str = Field(description="catalogue.image_file_path")
    total_quantity: int = Field(description="Added field: sum of inventory.quantity over all sizes.")
    sizes_in_stock: list[str] = Field(description="Added field: sizes with quantity > 0.")


class SearchResult(BaseModel):
    status: Literal["ok", "no_matches", "database_error"]
    query_used: str = Field(description="The search as understood, e.g. 'hoodie, navy, max $50, size M in stock'.")
    total_matches: int
    price_min: float | None = Field(default=None, description="Added field: lowest price across ALL matches (not just those listed).")
    price_max: float | None = Field(default=None, description="Added field: highest price across ALL matches.")
    products: list[ProductSummary] = Field(description="Up to `limit` matches, best first. May be fewer than total_matches.")
    message: str | None = None


class ProductDetails(BaseModel):
    status: Literal["ok", "not_found", "database_error"]
    product_id: str
    name: str | None = None
    garment_type: str | None = None
    description: str | None = Field(default=None, description="catalogue.description (full).")
    colors: list[str] = Field(default_factory=list)
    price: float | None = None
    image_path: str | None = None
    sizes: list[SizeAvailability] = Field(default_factory=list)
    total_quantity: int = 0
    message: str | None = None


class StockCheck(BaseModel):
    status: Literal["ok", "not_found", "size_not_offered", "database_error"]
    product_id: str
    product_name: str | None = None
    requested_size: str | None = None
    requested_size_available: bool | None = Field(default=None, description="True/False when a size was asked about.")
    requested_size_quantity: int | None = None
    sizes: list[SizeAvailability] = Field(default_factory=list, description="All sizes with live quantities.")
    available_sizes: list[str] = Field(default_factory=list)
    total_quantity: int = 0
    message: str | None = None


# ---------------------------------------------------------------------------
# Agent output (AI → code) and chat response (backend → website)
# ---------------------------------------------------------------------------


class AgentReply(BaseModel):
    """What the AI must return. The code turns product_ids into full product cards from the database."""

    reply: str = Field(description="Your message to the customer, in friendly plain text (no markdown tables).")
    display: Literal["none", "search_results", "selected_products", "no_results"] = Field(
        description=(
            "'none' = leave the product display unchanged (greetings, general questions, single-product answers). "
            "'no_results' = the customer asked to see a kind of product the store doesn't carry; the page shows a clear "
            "'no matching products' message. "
            "'search_results' = show ALL matches from your most recent search_products call on the page. "
            "'selected_products' = show only the products in product_ids."
        )
    )
    product_ids: list[str] = Field(
        default_factory=list,
        description="Products you recommend (must come from tool results in this conversation turn). Shown as cards in chat.",
    )
    results_heading: str | None = Field(
        default=None, description="Short heading for the page when display is not 'none', e.g. 'Navy hoodies under $50'."
    )


class ProductCard(BaseModel):
    """Everything the website needs to draw a product card. Filled in from the database by code."""

    product_id: str
    name: str
    price: float
    image_url: str
    short_description: str
    category_name: str
    total_stock: int
    sizes_in_stock: list[str]
    sizes: list[dict] = Field(default_factory=list)


class ChatResponse(BaseModel):
    """What the website receives for every chat message."""

    reply: str
    products: list[ProductCard] = Field(default_factory=list, description="Recommended products for cards in the chat.")
    display: Literal["none", "results"] = "none"
    results_heading: str | None = None
    results: list[ProductCard] = Field(default_factory=list, description="Products for the main page display.")
    saved: bool = Field(description="True if this exchange was stored in the customer's history (signed-in only).")


class ChatHistoryMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str
    products: list[ProductCard] = Field(default_factory=list)
    created_at: str


# ---------------------------------------------------------------------------
# Problem 9: recommendations and alternatives
# ---------------------------------------------------------------------------

class Recommendation(BaseModel):
    product: ProductSummary
    reasons: list[str] = Field(description="Facts checked by code, e.g. 'within your $75 budget ($68.00)', 'size M in stock (12)'.")
    size_quantity: int | None = Field(default=None, description="Stock in the requested size, if a size was given.")


class RecommendationResult(BaseModel):
    status: Literal["ok", "no_matches", "database_error"]
    criteria: str = Field(description="The request as understood, e.g. 'budget $75, size M, occasion graduation'.")
    total_candidates: int = Field(description="Products meeting every hard requirement (budget, size, type, color).")
    recommendations: list[Recommendation]
    relaxed: list[str] = Field(default_factory=list, description="Soft preferences that had to be dropped to find anything.")
    message: str | None = None


class Alternative(BaseModel):
    product: ProductSummary
    size_quantity: int | None = Field(description="Stock in the requested size.")
    similarity: list[str] = Field(description="Why it's similar, e.g. 'same type (hoodie)', 'shares navy', 'price within $10'.")


class AlternativesResult(BaseModel):
    status: Literal["ok", "not_found", "original_available", "no_alternatives", "database_error"]
    original_product_id: str
    original_name: str | None = None
    requested_size: str | None = None
    original_size_quantity: int | None = Field(default=None, description="Stock of the original in the requested size (0 = sold out).")
    alternatives: list[Alternative] = Field(default_factory=list, description="Up to 3, best first; all in stock in the requested size.")
    message: str | None = None
