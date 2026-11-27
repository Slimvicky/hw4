"""Audit trail (Problem 12): a permanent record of what the shopping assistant did.

- File: output/audit_trail.json. New records are APPENDED; old ones are never removed, so the
  history survives restarts. Each save writes a temporary file and swaps it in, so the file is
  always valid JSON even if the server stops mid-write.
- One "tool_call" record per tool the agent uses (time, tool, short argument summary, short result
  summary) and one "run_finished" record per customer message (stop reason, AI requests, tokens).
- Privacy: no passwords, hashes, API keys, emails, names, user ids or chat text are written.
  Customers appear only as "signed-in customer" or "guest"; argument and result summaries are
  scrubbed for anything that looks like a key, email or phone number.
"""

from __future__ import annotations

import json
import re
import secrets
import threading
from datetime import datetime, timezone
from functools import wraps
from pathlib import Path

AUDIT_FILE = Path(__file__).resolve().parents[1] / "output" / "audit_trail.json"
_lock = threading.Lock()

_SECRET = re.compile(r"(sk-[A-Za-z0-9_\-]{8,}|Bearer\s+\S+|pbkdf2_sha256\$\S+)")
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_PHONE = re.compile(r"\+?\d[\d\s().-]{8,}\d")


def scrub(text: str, limit: int = 300) -> str:
    text = _SECRET.sub("<removed>", str(text))
    text = _EMAIL.sub("<email removed>", text)
    text = _PHONE.sub("<number removed>", text)
    return text if len(text) <= limit else text[:limit] + "…"


def new_run_id() -> str:
    return f"run-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}-{secrets.token_hex(3)}"


def append(record: dict) -> None:
    record = {"timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"), **record}
    with _lock:
        data = {"description": "Campus Customs shopping assistant audit trail. Records are appended and never deleted.",
                "entries": []}
        if AUDIT_FILE.exists():
            try:
                data = json.loads(AUDIT_FILE.read_text())
            except ValueError:  # never silently lose history: keep the damaged file aside
                AUDIT_FILE.replace(AUDIT_FILE.with_name(f"audit_trail.damaged-{datetime.now():%Y%m%d%H%M%S}.json"))
        data["entries"].append(record)
        AUDIT_FILE.parent.mkdir(exist_ok=True)
        tmp = AUDIT_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False))
        tmp.replace(AUDIT_FILE)


def _summarize_result(result) -> str:
    """A short, privacy-safe summary of what a tool returned."""
    d = result.model_dump() if hasattr(result, "model_dump") else result
    if not isinstance(d, dict):
        return scrub(d)
    parts = [f"status={d.get('status')}"]
    if "total_matches" in d:
        parts.append(f"{d['total_matches']} matches")
        if d.get("price_min") is not None:
            parts.append(f"${d['price_min']:g}–${d['price_max']:g}")
        parts.append("top: " + ", ".join(p["product_id"] for p in d.get("products", [])[:5]))
    if "recommendations" in d:
        parts.append(f"{d.get('total_candidates')} candidates; picked: " +
                     ", ".join(f"{r['product']['product_id']} ${r['product']['price']:g}" for r in d["recommendations"]))
    if "alternatives" in d:
        parts.append(f"original {d.get('original_product_id')} {d.get('requested_size')} qty={d.get('original_size_quantity')}; "
                     "alternatives: " + ", ".join(a["product"]["product_id"] for a in d["alternatives"]))
    if d.get("name") and "price" in d:
        parts.append(f"{d['product_id']} ${d['price']:g}, total stock {d.get('total_quantity')}")
    if "requested_size_available" in d:
        parts.append(f"{d.get('product_id')} size {d.get('requested_size') or 'all'}: "
                     f"available={d.get('requested_size_available')} qty={d.get('requested_size_quantity')}; "
                     f"in stock: {','.join(d.get('available_sizes', []))}")
    return scrub("; ".join(parts))


def audited(tool):
    """Wrap an agent tool so every call is written to the audit trail (signature and docs are kept)."""

    @wraps(tool)
    async def wrapper(ctx, *args, **kwargs):
        args_summary = scrub(", ".join([*map(repr, args), *(f"{k}={v!r}" for k, v in kwargs.items()
                                                           if v not in ("", None))]) or "(none)")
        try:
            result = await tool(ctx, *args, **kwargs)
        except Exception as exc:
            append({"run_id": getattr(ctx.deps, "run_id", None), "event": "tool_call", "tool": tool.__name__,
                    "arguments": args_summary, "result": f"error: {type(exc).__name__}"})
            raise
        append({"run_id": getattr(ctx.deps, "run_id", None), "event": "tool_call", "tool": tool.__name__,
                "arguments": args_summary, "result": _summarize_result(result)})
        return result

    return wrapper
