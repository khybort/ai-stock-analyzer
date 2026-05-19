"""Thin async client for the Prometheus HTTP API.

Used by the admin panel to surface live LLM token consumption + cost in the
same shape Grafana renders, without exposing Prometheus directly to the UI.
"""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

import aiohttp

from src.config import settings

logger = logging.getLogger(__name__)


async def _query(promql: str, *, timeout: int = 8) -> List[Dict[str, Any]]:
    """Run an instant PromQL query, return the `result` list (vector or empty)."""
    url = f"{settings.PROMETHEUS_URL.rstrip('/')}/api/v1/query"
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, params={"query": promql}, timeout=timeout) as resp:
                if resp.status != 200:
                    logger.warning(f"Prometheus query {promql!r} returned {resp.status}")
                    return []
                payload = await resp.json()
                if payload.get("status") != "success":
                    return []
                return payload.get("data", {}).get("result", []) or []
    except Exception as e:
        logger.warning(f"Prometheus query failed ({promql!r}): {e}")
        return []


def _first_value(result: List[Dict[str, Any]]) -> float:
    """Sum all sample values from an instant query (works for vectors with
    multiple series — Prometheus already aggregates if the query said `sum()`).
    """
    total = 0.0
    for entry in result:
        try:
            total += float(entry["value"][1])
        except (KeyError, IndexError, ValueError, TypeError):
            continue
    return total


async def get_llm_usage_summary(window: str = "24h") -> Dict[str, Any]:
    """Return aggregate LLM usage + per-(provider, model, operation) breakdown.

    `window` is a Prometheus range like "1h", "24h", "7d".
    """
    total_tokens_q = f"sum(increase(llm_tokens_total[{window}]))"
    total_cost_q = f"sum(increase(llm_cost_usd_total[{window}]))"
    total_calls_q = f"sum(increase(llm_calls_total[{window}]))"
    error_calls_q = f'sum(increase(llm_calls_total{{status="error"}}[{window}]))'

    breakdown_tokens_q = (
        f"sum by (provider, model, operation, token_type) "
        f"(increase(llm_tokens_total[{window}]))"
    )
    breakdown_cost_q = (
        f"sum by (provider, model, operation) (increase(llm_cost_usd_total[{window}]))"
    )
    breakdown_calls_q = (
        f"sum by (provider, model, operation, status) (increase(llm_calls_total[{window}]))"
    )

    import asyncio

    (
        total_tokens,
        total_cost,
        total_calls,
        error_calls,
        breakdown_tokens,
        breakdown_cost,
        breakdown_calls,
    ) = await asyncio.gather(
        _query(total_tokens_q),
        _query(total_cost_q),
        _query(total_calls_q),
        _query(error_calls_q),
        _query(breakdown_tokens_q),
        _query(breakdown_cost_q),
        _query(breakdown_calls_q),
    )

    # Build a (provider, model, operation) → metric dict
    by_key: Dict[tuple, Dict[str, Any]] = {}

    def _key(metric: Dict[str, str]) -> tuple:
        return (
            metric.get("provider", "unknown"),
            metric.get("model", "unknown"),
            metric.get("operation", "unknown"),
        )

    for entry in breakdown_tokens:
        metric = entry.get("metric", {})
        k = _key(metric)
        slot = by_key.setdefault(
            k,
            {
                "provider": k[0],
                "model": k[1],
                "operation": k[2],
                "tokens": {},
                "cost_usd": 0.0,
                "calls": 0,
                "errors": 0,
            },
        )
        token_type = metric.get("token_type", "unknown")
        try:
            slot["tokens"][token_type] = slot["tokens"].get(token_type, 0) + float(
                entry["value"][1]
            )
        except (KeyError, IndexError, ValueError, TypeError):
            continue

    for entry in breakdown_cost:
        metric = entry.get("metric", {})
        k = _key(metric)
        slot = by_key.setdefault(
            k,
            {
                "provider": k[0],
                "model": k[1],
                "operation": k[2],
                "tokens": {},
                "cost_usd": 0.0,
                "calls": 0,
                "errors": 0,
            },
        )
        try:
            slot["cost_usd"] += float(entry["value"][1])
        except (KeyError, IndexError, ValueError, TypeError):
            continue

    for entry in breakdown_calls:
        metric = entry.get("metric", {})
        k = _key(metric)
        slot = by_key.setdefault(
            k,
            {
                "provider": k[0],
                "model": k[1],
                "operation": k[2],
                "tokens": {},
                "cost_usd": 0.0,
                "calls": 0,
                "errors": 0,
            },
        )
        try:
            count = float(entry["value"][1])
        except (KeyError, IndexError, ValueError, TypeError):
            count = 0.0
        if metric.get("status") == "error":
            slot["errors"] += count
        slot["calls"] += count

    breakdown = sorted(
        by_key.values(),
        key=lambda row: row.get("cost_usd", 0.0),
        reverse=True,
    )
    # Round + cast for clean JSON.
    for row in breakdown:
        row["cost_usd"] = round(row["cost_usd"], 6)
        row["calls"] = int(row["calls"])
        row["errors"] = int(row["errors"])
        row["tokens"] = {k: int(v) for k, v in row["tokens"].items()}
        row["total_tokens"] = sum(row["tokens"].values())

    return {
        "window": window,
        "total_tokens": int(_first_value(total_tokens)),
        "total_cost_usd": round(_first_value(total_cost), 4),
        "total_calls": int(_first_value(total_calls)),
        "error_calls": int(_first_value(error_calls)),
        "breakdown": breakdown,
    }
