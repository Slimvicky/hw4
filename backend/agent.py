"""The Campus Customs shopping assistant (PydanticAI).

- Model: gpt-6-luna, called directly through OpenAI with OPENAI_API_KEY from a .env file
  (the key stays on the server; the website never sees it).
- Instructions: loaded from backend/prompts/prompt.md, plus a short per-request note about the
  page the customer is on and their first name (if signed in).
- Tools: read-only database lookups from tools.py.
- Output: AgentReply (models.py), checked by code before anything reaches the website.
"""

from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")

from dotenv import load_dotenv
from pydantic_ai import Agent, ModelRetry, NativeOutput, RunContext
from pydantic_ai.messages import ModelMessage, ModelRequest, ModelResponse, TextPart, UserPromptPart
from pydantic_ai.models.openai import OpenAIResponsesModel
from pydantic_ai.providers.openai import OpenAIProvider
from pydantic_ai.usage import UsageLimits

from models import AgentReply
from tools import AGENT_TOOLS, ChatDeps

BACKEND_DIR = Path(__file__).resolve().parent
PROMPT_FILE = BACKEND_DIR / "prompts" / "prompt.md"
MODEL_NAME = os.getenv("MODEL", "gpt-6-luna")

# ---- Cost and safety limits (explained in output/harness.md) ----
LIMITS = UsageLimits(request_limit=6, tool_calls_limit=8, total_tokens_limit=80_000)
MAX_REPLY_TOKENS = 1_500        # keeps answers short and cheap
RUN_TIMEOUT_SECONDS = 60        # a customer shouldn't wait longer than this
HISTORY_MESSAGES = 10           # earlier messages sent to the AI (5 back-and-forths)
OUTPUT_RETRIES = 2              # chances to fix an answer that breaks a rule


def _load_env() -> None:
    for folder in [BACKEND_DIR, *BACKEND_DIR.parents]:
        if (folder / ".env").is_file():
            load_dotenv(folder / ".env")
            return


def _model() -> OpenAIResponsesModel:
    _load_env()
    key = os.getenv("OPENAI_API_KEY", "").strip()
    if not key:
        raise RuntimeError("OPENAI_API_KEY is not set")
    return OpenAIResponsesModel(MODEL_NAME, provider=OpenAIProvider(api_key=key))


agent = Agent(
    deps_type=ChatDeps,
    # NativeOutput: the answer comes back as structured JSON without forcing a tool call,
    # so a simple greeting needs no database search.
    output_type=NativeOutput(AgentReply),
    system_prompt=PROMPT_FILE.read_text(encoding="utf-8"),
    tools=AGENT_TOOLS,
    retries=OUTPUT_RETRIES,
    model_settings={"max_tokens": MAX_REPLY_TOKENS},
)


@agent.instructions
def request_context(ctx: RunContext[ChatDeps]) -> str:
    """Per-request facts. Only the first name is shared with the AI, never email, password or user id."""
    d = ctx.deps
    lines = ["## This request"]
    lines.append(f"- Customer: signed in, first name {d.first_name}." if d.signed_in and d.first_name
                 else "- Customer: guest (not signed in).")
    page = d.page
    if page.page == "product" and page.product_id:
        lines.append(f"- The customer is viewing the product page for product_id '{page.product_id}'. "
                     "'This' / 'it' most likely means this product; look it up before answering.")
    else:
        lines.append(f"- The customer is on the {page.page} page.")
    return "\n".join(lines)


@agent.output_validator
def check_reply(ctx: RunContext[ChatDeps], out: AgentReply) -> AgentReply:
    """Never let the website receive products the agent didn't actually look up this turn."""
    unknown = [p for p in out.product_ids if p not in ctx.deps.seen_product_ids]
    if unknown:
        raise ModelRetry(f"These product_ids were not returned by a tool in this turn: {unknown}. "
                         "Only use ids from tool results, or look them up first.")
    if out.display == "search_results" and not ctx.deps.searched:
        raise ModelRetry("display='search_results' needs a search_products call in this turn. "
                         "Search first, or use display='none'.")
    if out.display == "selected_products" and not out.product_ids:
        raise ModelRetry("display='selected_products' needs product_ids. Add them, or use display='none'.")
    if not out.reply.strip():
        raise ModelRetry("reply must not be empty.")
    return out


def history_to_messages(history: list[tuple[str, str]]) -> list[ModelMessage]:
    """Turn (role, text) pairs into PydanticAI message history (text only, no old tool results)."""
    msgs: list[ModelMessage] = []
    for role, text in history[-HISTORY_MESSAGES:]:
        if role == "user":
            msgs.append(ModelRequest(parts=[UserPromptPart(content=text)]))
        else:
            msgs.append(ModelResponse(parts=[TextPart(content=text)]))
    # history must start with a user message
    while msgs and not isinstance(msgs[0], ModelRequest):
        msgs.pop(0)
    return msgs


async def run_chat(message: str, deps: ChatDeps, history: list[tuple[str, str]]):
    """Run one customer turn. Returns (AgentReply, usage)."""
    import asyncio

    # Put the page context right next to the message, so "this"/"it" means the product on screen,
    # even when the saved conversation talked about other products. (Only the AI sees this note;
    # the customer's saved message stays exactly as they typed it.)
    if deps.page.page == "product" and deps.page.product_id:
        message = f"[Customer is viewing the product page for product_id '{deps.page.product_id}'.]\n{message}"
    result = await asyncio.wait_for(
        agent.run(message, deps=deps, model=_model(), usage_limits=LIMITS,
                  message_history=history_to_messages(history) or None),
        timeout=RUN_TIMEOUT_SECONDS,
    )
    return result.output, result.usage
