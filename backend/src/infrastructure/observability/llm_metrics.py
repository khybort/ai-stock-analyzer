"""Prometheus metrics for LLM/AI token consumption + cost.

All AI calls (stock analysis, news sentiment, signal enrichment, etc.) flow
through `record_llm_call(...)` which increments counters per
(provider, model, operation, token_type). Grafana scrapes these via /metrics.
"""
from __future__ import annotations

import logging
import time
from contextlib import contextmanager
from typing import Any, Dict, Optional

from prometheus_client import Counter, Histogram

logger = logging.getLogger(__name__)


# Common label set keeps cardinality bounded:
#   provider:    anthropic | openai | gemini
#   model:       e.g. claude-sonnet-4-6, gpt-4o-mini, gemini-1.5-flash
#   operation:   stock_analysis | news_sentiment | signal_enrichment | ...
LLM_TOKENS_TOTAL = Counter(
    "llm_tokens_total",
    "Total LLM tokens consumed",
    ["provider", "model", "operation", "token_type"],
)

LLM_CALLS_TOTAL = Counter(
    "llm_calls_total",
    "Total LLM API calls (by outcome)",
    ["provider", "model", "operation", "status"],
)

LLM_CALL_DURATION = Histogram(
    "llm_call_duration_seconds",
    "LLM API call wall-clock duration",
    ["provider", "model", "operation"],
    buckets=(0.1, 0.25, 0.5, 1.0, 2.0, 4.0, 8.0, 16.0, 32.0, 64.0),
)

LLM_COST_USD_TOTAL = Counter(
    "llm_cost_usd_total",
    "Estimated LLM cost in USD",
    ["provider", "model", "operation"],
)


# Pricing snapshot — $ per 1K tokens. Source: provider docs as of 2026-05.
# Keys are case-insensitive substring matches against the model name so
# variants (e.g. claude-sonnet-4-6-20250101) reuse the same row.
# Tuple is (input_per_1k, output_per_1k, cache_write_per_1k, cache_read_per_1k).
_PRICING: Dict[str, tuple[float, float, float, float]] = {
    # Anthropic
    "claude-opus-4-7": (15.00 / 1000, 75.00 / 1000, 18.75 / 1000, 1.50 / 1000),
    "claude-opus-4-6": (15.00 / 1000, 75.00 / 1000, 18.75 / 1000, 1.50 / 1000),
    "claude-sonnet-4-6": (3.00 / 1000, 15.00 / 1000, 3.75 / 1000, 0.30 / 1000),
    "claude-haiku-4-5": (0.80 / 1000, 4.00 / 1000, 1.00 / 1000, 0.08 / 1000),
    "claude-sonnet-4": (3.00 / 1000, 15.00 / 1000, 3.75 / 1000, 0.30 / 1000),
    "claude-3-5-sonnet": (3.00 / 1000, 15.00 / 1000, 3.75 / 1000, 0.30 / 1000),
    "claude-3-5-haiku": (0.80 / 1000, 4.00 / 1000, 1.00 / 1000, 0.08 / 1000),
    "claude-3-opus": (15.00 / 1000, 75.00 / 1000, 18.75 / 1000, 1.50 / 1000),
    # OpenAI
    "gpt-4o-mini": (0.15 / 1000, 0.60 / 1000, 0.0, 0.075 / 1000),
    "gpt-4o": (2.50 / 1000, 10.00 / 1000, 0.0, 1.25 / 1000),
    "gpt-4-turbo": (10.00 / 1000, 30.00 / 1000, 0.0, 0.0),
    # Gemini
    "gemini-1.5-flash": (0.075 / 1000, 0.30 / 1000, 0.0, 0.01875 / 1000),
    "gemini-1.5-pro": (1.25 / 1000, 5.00 / 1000, 0.0, 0.3125 / 1000),
    "gemini-2.0-flash": (0.10 / 1000, 0.40 / 1000, 0.0, 0.025 / 1000),
}


def _pricing_for(model: str) -> Optional[tuple[float, float, float, float]]:
    """Best-match pricing row for the given model name (substring)."""
    lower = (model or "").lower()
    if not lower:
        return None
    # Prefer longest matching key for specificity.
    candidates = [k for k in _PRICING if k in lower]
    if not candidates:
        return None
    best = max(candidates, key=len)
    return _PRICING[best]


def record_llm_call(
    *,
    provider: str,
    model: str,
    operation: str,
    usage: Optional[Dict[str, int]] = None,
    duration_seconds: float = 0.0,
    status: str = "success",
) -> None:
    """Single-entry function for LLM observability.

    `usage` keys recognised:
      - input_tokens       (Anthropic / mapped from prompt_tokens for OpenAI)
      - output_tokens      (Anthropic / completion_tokens for OpenAI)
      - cache_creation_input_tokens   (Anthropic prompt-caching)
      - cache_read_input_tokens
    """
    provider = (provider or "unknown").lower()
    model = model or "unknown"
    operation = operation or "unknown"

    LLM_CALLS_TOTAL.labels(provider, model, operation, status).inc()
    if duration_seconds > 0:
        LLM_CALL_DURATION.labels(provider, model, operation).observe(duration_seconds)

    if not usage:
        return

    input_tokens = int(usage.get("input_tokens") or 0)
    output_tokens = int(usage.get("output_tokens") or 0)
    cache_write = int(usage.get("cache_creation_input_tokens") or 0)
    cache_read = int(usage.get("cache_read_input_tokens") or 0)

    if input_tokens:
        LLM_TOKENS_TOTAL.labels(provider, model, operation, "input").inc(input_tokens)
    if output_tokens:
        LLM_TOKENS_TOTAL.labels(provider, model, operation, "output").inc(output_tokens)
    if cache_write:
        LLM_TOKENS_TOTAL.labels(provider, model, operation, "cache_write").inc(cache_write)
    if cache_read:
        LLM_TOKENS_TOTAL.labels(provider, model, operation, "cache_read").inc(cache_read)

    pricing = _pricing_for(model)
    if pricing:
        p_in, p_out, p_cw, p_cr = pricing  # $ per 1K tokens
        cost = (
            input_tokens * p_in + output_tokens * p_out + cache_write * p_cw + cache_read * p_cr
        ) / 1000.0
        if cost > 0:
            LLM_COST_USD_TOTAL.labels(provider, model, operation).inc(cost)


@contextmanager
def llm_call_timer(provider: str, model: str, operation: str):
    """Context manager: times an LLM call and emits one metric at the end.

    Yields a mutable dict the caller fills with `usage` after the call.
    Status defaults to 'success'; set to 'error' to log a failure.

    Usage:
        with llm_call_timer("anthropic", model, op) as ctx:
            resp = client.messages.create(...)
            ctx["usage"] = {
                "input_tokens": resp.usage.input_tokens,
                "output_tokens": resp.usage.output_tokens,
            }
    """
    started = time.monotonic()
    ctx: Dict[str, Any] = {"usage": None, "status": "success"}
    try:
        yield ctx
    except Exception:
        ctx["status"] = "error"
        # Re-raise after recording
        elapsed = time.monotonic() - started
        try:
            record_llm_call(
                provider=provider,
                model=model,
                operation=operation,
                usage=ctx.get("usage"),
                duration_seconds=elapsed,
                status="error",
            )
        except Exception as metric_err:
            logger.debug(f"metric record failed: {metric_err}")
        raise
    else:
        elapsed = time.monotonic() - started
        try:
            record_llm_call(
                provider=provider,
                model=model,
                operation=operation,
                usage=ctx.get("usage"),
                duration_seconds=elapsed,
                status=ctx.get("status", "success"),
            )
        except Exception as metric_err:
            logger.debug(f"metric record failed: {metric_err}")
