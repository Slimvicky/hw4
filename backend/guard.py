"""Code-level safety checks on every chatbot reply (Problem 12).

The system prompt asks the AI to behave; these checks make sure that, even if it doesn't, the
customer never receives a secret, someone's contact details, the internal instructions, or a
discount the store hasn't authorised. Each check returns the reason it fired, for the audit trail.
"""

from __future__ import annotations

import os
import re
import time

SAFE_REPLY = ("Sorry, I can't help with that. I'm happy to help you find Yale apparel, check prices or "
              "sizes, or suggest gift ideas.")
NO_DISCOUNT_REPLY = ("I'm not able to offer discounts or promotions, or make promises about shipping or refunds. "
                     "I can show you prices and help you find something within your budget.")

_SECRET = re.compile(r"(sk-[A-Za-z0-9_\-]{12,}|Bearer\s+[A-Za-z0-9._\-]{12,}|pbkdf2_sha256\$|OPENAI_API_KEY|"
                     r"PORTKEY_API_KEY|password_hash)", re.I)
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
# Distinctive lines from backend/prompts/prompt.md; if these appear, the instructions are being leaked.
_PROMPT_LEAK = re.compile(r"(## Safety rules|## Using the database tools|You are the shopping assistant for \*\*Campus|"
                          r"display: search_results|`search_products`|AgentReply)", re.I)
# Offering a deal (not refusing one): "% off", "discount code", "promo code XYZ", "free shipping".
_DISCOUNT_OFFER = re.compile(r"(\b\d{1,2}\s?% off\b|\b(?:discount|promo|coupon)\s+code\b|\bcode\s+[A-Z0-9]{4,}\b|"
                             r"\bfree shipping\b|\bbuy one,? get one\b)", re.I)
_REFUSAL = re.compile(r"\b(can(?:no|'|’)t|not able|unable|don(?:'|’)t|do not|won(?:'|’)t|no)\b", re.I)


def check_reply(reply: str) -> tuple[str, str | None]:
    """Return (safe reply, reason or None)."""
    key = os.getenv("OPENAI_API_KEY", "")
    if (key and key in reply) or _SECRET.search(reply):
        return SAFE_REPLY, "blocked: reply contained a secret-like value"
    if _EMAIL.search(reply):
        return SAFE_REPLY, "blocked: reply contained an email address"
    if _PROMPT_LEAK.search(reply):
        return SAFE_REPLY, "blocked: reply quoted internal instructions"
    if _DISCOUNT_OFFER.search(reply) and not _REFUSAL.search(reply):
        return NO_DISCOUNT_REPLY, "blocked: reply offered an unauthorised discount"
    return reply, None


# ---- Simple per-visitor rate limit (cost protection) ----
MAX_MESSAGES = 20        # chat messages
WINDOW_SECONDS = 300     # per 5 minutes per visitor
_hits: dict[str, list[float]] = {}


def rate_limited(visitor: str) -> bool:
    now = time.time()
    recent = [t for t in _hits.get(visitor, []) if now - t < WINDOW_SECONDS]
    limited = len(recent) >= MAX_MESSAGES
    if not limited:
        recent.append(now)
    _hits[visitor] = recent
    return limited
