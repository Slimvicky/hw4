"""Campus Customs backend (FastAPI).

Run from the backend folder:
    cd backend && ../.venv/bin/uvicorn main:app --reload --port 8000

Routes
  GET  /api/health                 database status
  GET  /api/products               list + search/filter (q, category, color, min_price, max_price, in_stock, sort)
  GET  /api/products/{product_id}  one product with stock by size
  GET  /api/filters                categories, colors and price range for the filter menus
  GET  /api/featured               products for the home page
  GET  /media/products/{file}      product photos (from data/products)
  POST /api/auth/register          create an account
  POST /api/auth/login             log in (sets an HttpOnly session cookie)
  POST /api/auth/logout            log out (ends the session)
  GET  /api/auth/me                who is signed in (first name only)
  GET  /api/account                example of a page that requires being signed in
  GET/POST /api/wishlist, DELETE /api/wishlist/{id}   saved favorites (signed-in customers)
  POST /api/chat                   send a message to the shopping assistant (PydanticAI agent)
  GET  /api/chat/history           the signed-in customer's own saved conversation
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # so "import auth" works from any folder

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

import asyncio

import agent as agent_module
import audit
import auth
import guard
import catalogue
import chat_store
import images
import wishlist
from database import IMAGES_DIR, DatabaseUnavailable, read_db
from models import ChatHistoryMessage, ChatRequest, ChatResponse, ProductCard
from tools import ChatDeps

log = logging.getLogger("campus_customs")
logging.basicConfig(level=logging.INFO)

app = FastAPI(title="Campus Customs API", version="0.2.0")

# The Vite dev server (port 5173) proxies /api and /media, so this is only a fallback.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.exception_handler(DatabaseUnavailable)
async def database_unavailable(_: Request, exc: DatabaseUnavailable):
    log.error("Database unavailable: %s", exc)
    return JSONResponse(status_code=503, content={"detail": "Our product database is temporarily unavailable. Please try again shortly."})


@app.exception_handler(auth.AuthError)
async def auth_error(_: Request, exc: auth.AuthError):
    return JSONResponse(status_code=exc.status, content={"detail": exc.message, "field_errors": exc.field_errors})


# ---------------------------------------------------------------------------
# Products
# ---------------------------------------------------------------------------

@app.get("/api/health")
def health():
    with read_db() as db:
        products = db.execute("SELECT COUNT(*) FROM catalogue").fetchone()[0]
    return {"status": "ok", "products": products}


@app.get("/api/products")
def products(q: str = "", category: str = "", color: str = "",
             min_price: float | None = Query(None, ge=0), max_price: float | None = Query(None, ge=0),
             in_stock: bool = False, sort: str = "featured", size: str = "", collection: str = ""):
    items = catalogue.list_products(q, category, color, min_price, max_price, in_stock, sort, size)
    if collection:
        keep = {p["product_id"] for p in catalogue.collection_items(collection)}
        items = [p for p in items if p["product_id"] in keep]
    return {"count": len(items), "products": items}


@app.get("/api/products/{product_id}")
def product(product_id: str):
    item = catalogue.get_product(product_id)
    if item is None:
        raise HTTPException(status_code=404, detail="We couldn't find that product.")
    return item


@app.get("/api/filters")
def filter_options():
    return catalogue.filters()


@app.get("/api/collections")
def collections():
    """Curated shopping sections for the home page (Problem 10)."""
    return {"collections": catalogue.collections_overview()}


@app.get("/api/featured")
def featured():
    return {"products": catalogue.featured()}


@app.get("/media/products/{filename}")
def product_image(filename: str):
    path = (IMAGES_DIR / filename).resolve()
    if path.parent != IMAGES_DIR.resolve() or path.suffix.lower() not in {".jpg", ".jpeg", ".png", ".webp"}:
        raise HTTPException(status_code=404, detail="Image not found")
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Image not found")
    try:
        cleaned = images.cleaned_jpeg(path, path.stat().st_mtime)
    except Exception:  # unreadable image: fall back to the original file
        cleaned = None
    if cleaned:
        return Response(content=cleaned, media_type="image/jpeg", headers={"Cache-Control": "public, max-age=3600"})
    return FileResponse(path, headers={"Cache-Control": "public, max-age=3600"})


# ---------------------------------------------------------------------------
# Accounts
# ---------------------------------------------------------------------------

class RegisterIn(BaseModel):
    first_name: str = ""
    last_name: str = ""
    email: str = ""
    password: str = ""
    confirm_password: str = ""


class LoginIn(BaseModel):
    email: str = ""
    password: str = ""


def current_user(request: Request) -> auth.PublicUser | None:
    return auth.session_user(request.cookies.get(auth.SESSION_COOKIE))


def require_user(user: auth.PublicUser | None = Depends(current_user)) -> auth.PublicUser:
    if user is None:
        raise HTTPException(status_code=401, detail="Please log in to continue.")
    return user


@app.post("/api/auth/register", status_code=201)
def register(body: RegisterIn):
    auth.register(body.first_name, body.last_name, body.email, body.password, body.confirm_password)
    return {"message": "Your account has been created. Please log in."}


@app.post("/api/auth/login")
def login(body: LoginIn, response: Response):
    user = auth.authenticate(body.email, body.password)
    token = auth.create_session(user.id)
    response.set_cookie(auth.SESSION_COOKIE, token, httponly=True, samesite="lax", secure=False,
                        max_age=auth.SESSION_DAYS * 86400, path="/")
    return {"user": {"first_name": user.first_name}}


@app.post("/api/auth/logout")
def logout(request: Request, response: Response):
    auth.end_session(request.cookies.get(auth.SESSION_COOKIE))
    chat_store.guest_clear(request.cookies.get(chat_store.GUEST_COOKIE))
    response.delete_cookie(auth.SESSION_COOKIE, path="/")
    response.delete_cookie(chat_store.GUEST_COOKIE, path="/")
    return {"message": "You have been logged out."}


@app.get("/api/auth/me")
def me(user: auth.PublicUser | None = Depends(current_user)):
    return {"user": {"first_name": user.first_name} if user else None}


@app.get("/api/account")
def account(user: auth.PublicUser = Depends(require_user)):
    return {"first_name": user.first_name, "message": "You are signed in."}


# ---------------------------------------------------------------------------
# Chat: the PydanticAI shopping assistant
# ---------------------------------------------------------------------------

def _cards(ids: list[str]) -> list[ProductCard]:
    """Build product cards from the live database (never from the AI's text)."""
    by_id = {p["product_id"]: p for p in catalogue.list_products()} if ids else {}
    keys = ("product_id", "name", "price", "image_url", "short_description", "category_name",
            "total_stock", "sizes_in_stock", "sizes")
    return [ProductCard(**{k: by_id[i][k] for k in keys}) for i in dict.fromkeys(ids) if i in by_id]


@app.post("/api/chat", response_model=ChatResponse)
async def chat(body: ChatRequest, request: Request, response: Response):
    user = current_user(request)  # identity from the session cookie only
    visitor = f"user:{user.id}" if user else f"guest:{request.cookies.get(chat_store.GUEST_COOKIE) or request.client.host}"
    if guard.rate_limited(visitor):
        audit.append({"run_id": None, "event": "run_finished", "customer": "signed-in customer" if user else "guest",
                      "stop_reason": "refused: too many messages (rate limit)"})
        return JSONResponse(status_code=429, content={"detail": "You're sending messages very quickly. Please wait a moment and try again."})
    deps = ChatDeps(page=body.context, run_id=audit.new_run_id())
    if user:
        acct = auth.account_for_agent(user.id) or {}
        deps.user_id, deps.first_name = user.id, acct.get("first_name", user.first_name)
        deps.full_name, deps.email = acct.get("full_name"), acct.get("email")
        history = chat_store.history_for_agent(user.id, agent_module.HISTORY_MESSAGES)
        gid = None
    else:
        gid = chat_store.guest_id(request.cookies.get(chat_store.GUEST_COOKIE))
        response.set_cookie(chat_store.GUEST_COOKIE, gid, httponly=True, samesite="lax", max_age=7200, path="/")
        history = chat_store.guest_history(gid)

    base = {"run_id": deps.run_id, "event": "run_finished", "customer": "signed-in customer" if user else "guest",
            "page": body.context.page, "viewing_product": body.context.product_id,
            "message_length": len(body.message)}
    try:
        out, usage = await agent_module.run_chat(body.message.strip(), deps, history)
    except asyncio.TimeoutError:
        log.warning("chat timeout")
        audit.append({**base, "stop_reason": f"stopped: time limit ({agent_module.RUN_TIMEOUT_SECONDS}s)"})
        return JSONResponse(status_code=504, content={"detail": "Sorry, that took too long. Please try again."})
    except Exception as exc:  # AI service down, limits reached, bad output after retries...
        log.warning("chat failed: %s", type(exc).__name__)
        reason = {"UsageLimitExceeded": "stopped: request/tool-call/token limit reached",
                  "UnexpectedModelBehavior": "stopped: answer failed the code checks after retries"}.get(
            type(exc).__name__, f"error: {type(exc).__name__}")
        audit.append({**base, "stop_reason": reason, "tools_called": len(deps.tool_calls)})
        return JSONResponse(status_code=503, content={
            "detail": "Sorry, I'm having trouble answering right now. Please try again in a moment."})

    # Code-level safety net: secrets, emails, leaked instructions, unauthorised discounts.
    out.reply, blocked = guard.check_reply(out.reply)
    if blocked:
        out.product_ids, out.display = [], "none"
    audit.append({**base, "stop_reason": blocked or "completed: answer returned", "display": out.display,
                  "products_recommended": out.product_ids, "tools_called": len(deps.tool_calls),
                  "model_requests": usage.requests, "total_tokens": usage.total_tokens})

    log.info("chat ok: %s requests, %s tokens, tools=%s", usage.requests, usage.total_tokens, deps.tool_calls)
    cards = _cards(out.product_ids)
    if out.display == "search_results":
        results, display = _cards(deps.turn_search_ids), "results"  # every match from this turn's searches
    elif out.display == "no_results" or (out.display == "none" and deps.searched
                                         and not any(deps.search_match_counts) and not out.product_ids):
        # The customer asked for products and nothing exists (e.g. hats): show a clear "no matches" page.
        results, display = [], "results"
    elif out.display == "selected_products":
        results, display = cards, "results"
    else:
        results, display = [], "none"

    saved = False
    if user:
        try:
            chat_store.save_exchange(user.id, body.message.strip(), out.reply, [c.product_id for c in cards],
                                     [c.product_id for c in results])
            saved = True
        except DatabaseUnavailable:
            log.warning("could not save chat history")
    else:
        chat_store.guest_add(gid, body.message.strip(), out.reply, [c.product_id for c in cards])

    if display == "results" and not results and not out.results_heading:
        out.results_heading = "No matching products"
    return ChatResponse(reply=out.reply, products=cards, display=display,
                        results_heading=(out.results_heading or deps.last_search_label.capitalize()
                                         or ("Recommended for you" if display == "results" else "")) or None,
                        results=results, saved=saved)


@app.get("/api/chat/history", response_model=list[ChatHistoryMessage])
def chat_history(user: auth.PublicUser | None = Depends(current_user)):
    """The signed-in customer's own saved conversation (empty for guests)."""
    if user is None:
        return []
    msgs = chat_store.load_history(user.id)
    return [ChatHistoryMessage(role=m["role"], content=m["content"], products=_cards(m["product_ids"]),
                               created_at=m["created_at"]) for m in msgs if m["role"] in ("user", "assistant")]


# ---------------------------------------------------------------------------
# Wishlist (Problem 9): signed-in customers only; guests keep favorites in their browser
# ---------------------------------------------------------------------------

class WishlistIn(BaseModel):
    product_ids: list[str] = []


@app.get("/api/wishlist")
def get_wishlist(user: auth.PublicUser = Depends(require_user)):
    ids = wishlist.list_ids(user.id)
    return {"product_ids": ids, "products": [c.model_dump() for c in _cards(ids)]}


@app.post("/api/wishlist")
def add_to_wishlist(body: WishlistIn, user: auth.PublicUser = Depends(require_user)):
    wishlist.add(user.id, [p for p in body.product_ids[:200] if isinstance(p, str)])
    return {"product_ids": wishlist.list_ids(user.id)}


@app.delete("/api/wishlist/{product_id}")
def remove_from_wishlist(product_id: str, user: auth.PublicUser = Depends(require_user)):
    wishlist.remove(user.id, product_id)
    return {"product_ids": wishlist.list_ids(user.id)}
