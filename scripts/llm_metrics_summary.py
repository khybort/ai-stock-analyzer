#!/usr/bin/env python3
"""Parse Prometheus-format LLM metrics and print a human summary.

Reads metric text from stdin (or --url). Three modes:
  summary       — totals + per (provider, model)
  cost          — per (provider, model, operation) cost breakdown
  by-operation  — per operation, split by token_type

The metrics are produced by
backend/src/infrastructure/observability/llm_metrics.py:
  llm_tokens_total{provider, model, operation, token_type}
  llm_calls_total{provider, model, operation, status}
  llm_call_duration_seconds_bucket{...}
  llm_cost_usd_total{provider, model, operation}

Usage:
  python scripts/llm_metrics_summary.py --url https://… --bearer "$TOKEN" --mode summary
  curl … | python scripts/llm_metrics_summary.py --mode cost

No external deps beyond `prometheus_client` (already in requirements). The
table uses `tabulate` when available, else a fixed-width fallback.
"""
from __future__ import annotations

import argparse
import re
import ssl
import sys
from collections import defaultdict
from typing import Dict, Iterable, List, Tuple


def _fetch(url: str, bearer: str | None) -> str:
    """Pull metrics text from an HTTP endpoint."""
    import urllib.request

    req = urllib.request.Request(url)
    if bearer:
        req.add_header("Authorization", f"Bearer {bearer}")
    # Allow self-signed certs (Caddy internal CA in dev).
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    with urllib.request.urlopen(req, timeout=15, context=ctx) as resp:
        return resp.read().decode("utf-8", errors="replace")


# Pure-stdlib parser for the Prometheus text exposition format.
# `prometheus_client` is heavy and only needed in the backend container;
# Make targets run on the user's laptop without extra installs.
_SAMPLE_RE = re.compile(
    r"^(?P<name>[a-zA-Z_:][a-zA-Z0-9_:]*)"
    r"(?:\{(?P<labels>[^}]*)\})?"
    r"\s+(?P<value>-?(?:NaN|inf|[0-9.eE+\-]+))"
    r"(?:\s+\d+)?\s*$"
)
_LABEL_RE = re.compile(r'([a-zA-Z_][a-zA-Z0-9_]*)="((?:[^"\\]|\\.)*)"')


def _parse(body: str):
    """Yield (name, labels_dict, value) per sample. Stdlib only.

    Matches the metric lines emitted by prometheus_client; skips # HELP /
    # TYPE comment lines. Histogram _bucket / _sum / _count lines are
    yielded with their full names (callers can filter as needed).
    """
    for line in body.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        m = _SAMPLE_RE.match(line)
        if not m:
            continue
        labels: Dict[str, str] = {}
        label_blob = m.group("labels") or ""
        for lm in _LABEL_RE.finditer(label_blob):
            labels[lm.group(1)] = lm.group(2).encode("utf-8").decode("unicode_escape")
        try:
            value = float(m.group("value"))
        except ValueError:
            continue
        yield m.group("name"), labels, value


def _format_table(headers: List[str], rows: List[List[str]]) -> str:
    try:
        from tabulate import tabulate

        return tabulate(rows, headers=headers, tablefmt="github", floatfmt=".4f")
    except ImportError:
        widths = [len(h) for h in headers]
        for r in rows:
            for i, c in enumerate(r):
                widths[i] = max(widths[i], len(str(c)))
        line = "  ".join(h.ljust(widths[i]) for i, h in enumerate(headers))
        sep = "  ".join("-" * w for w in widths)
        body_lines = [
            "  ".join(str(c).ljust(widths[i]) for i, c in enumerate(r)) for r in rows
        ]
        return "\n".join([line, sep, *body_lines])


def _fmt(v: float, precision: int = 2) -> str:
    if v >= 1e9:
        return f"{v/1e9:.{precision}f}B"
    if v >= 1e6:
        return f"{v/1e6:.{precision}f}M"
    if v >= 1e3:
        return f"{v/1e3:.{precision}f}k"
    return f"{v:.{precision}f}"


def mode_summary(samples: Iterable[Tuple[str, Dict[str, str], float]]) -> str:
    by_model: Dict[Tuple[str, str], Dict[str, float]] = defaultdict(
        lambda: {"tokens": 0.0, "calls": 0.0, "cost": 0.0, "errors": 0.0}
    )
    totals = {"tokens": 0.0, "calls": 0.0, "cost": 0.0, "errors": 0.0}

    for name, labels, value in samples:
        key = (labels.get("provider", "?"), labels.get("model", "?"))
        if name == "llm_tokens_total":
            by_model[key]["tokens"] += value
            totals["tokens"] += value
        elif name == "llm_calls_total":
            by_model[key]["calls"] += value
            totals["calls"] += value
            if labels.get("status") not in ("success", "ok", "", None):
                by_model[key]["errors"] += value
                totals["errors"] += value
        elif name == "llm_cost_usd_total":
            by_model[key]["cost"] += value
            totals["cost"] += value

    err_rate = (totals["errors"] / totals["calls"] * 100) if totals["calls"] else 0.0
    lines = [
        "=" * 60,
        "LLM USAGE — totals across the cluster",
        "=" * 60,
        f"  Tokens:    {_fmt(totals['tokens'], 0)}",
        f"  Calls:     {_fmt(totals['calls'], 0)}",
        f"  Cost:      ${totals['cost']:.4f}",
        f"  Err rate:  {err_rate:.2f}%",
        "",
        "Per provider/model",
    ]
    rows = []
    for (provider, model), v in sorted(
        by_model.items(), key=lambda kv: -kv[1]["cost"]
    ):
        rows.append(
            [
                provider,
                model,
                _fmt(v["tokens"], 0),
                _fmt(v["calls"], 0),
                f"${v['cost']:.4f}",
                _fmt(v["errors"], 0),
            ]
        )
    lines.append(
        _format_table(["provider", "model", "tokens", "calls", "cost", "errors"], rows)
    )
    return "\n".join(lines)


def mode_cost(samples: Iterable[Tuple[str, Dict[str, str], float]]) -> str:
    rows_in: Dict[Tuple[str, str, str], float] = defaultdict(float)
    for name, labels, value in samples:
        if name != "llm_cost_usd_total":
            continue
        rows_in[
            (
                labels.get("provider", "?"),
                labels.get("model", "?"),
                labels.get("operation", "?"),
            )
        ] += value

    total = sum(rows_in.values())
    rows = []
    for (provider, model, op), v in sorted(rows_in.items(), key=lambda kv: -kv[1]):
        share = (v / total * 100) if total else 0
        rows.append([provider, model, op, f"${v:.4f}", f"{share:.1f}%"])

    return "\n".join(
        [
            f"LLM cost breakdown — total ${total:.4f}",
            "",
            _format_table(["provider", "model", "operation", "cost", "%"], rows),
        ]
    )


def mode_by_operation(samples: Iterable[Tuple[str, Dict[str, str], float]]) -> str:
    by_op: Dict[Tuple[str, str], float] = defaultdict(float)
    for name, labels, value in samples:
        if name != "llm_tokens_total":
            continue
        by_op[
            (labels.get("operation", "?"), labels.get("token_type", "?"))
        ] += value

    operations = sorted({op for op, _ in by_op})
    token_types = sorted({tt for _, tt in by_op})
    rows = []
    for op in operations:
        row = [op]
        total = 0.0
        for tt in token_types:
            v = by_op.get((op, tt), 0.0)
            total += v
            row.append(_fmt(v, 0))
        row.append(_fmt(total, 0))
        rows.append(row)

    headers = ["operation", *token_types, "total"]
    return "\n".join(["Tokens by operation × token_type", "", _format_table(headers, rows)])


def main() -> int:
    p = argparse.ArgumentParser(description="LLM metrics summary")
    p.add_argument(
        "--mode",
        choices=["summary", "cost", "by-operation"],
        default="summary",
    )
    p.add_argument("--url", help="HTTP endpoint serving metrics. If omitted, reads stdin.")
    p.add_argument("--bearer", help="Authorization bearer token for --url.")
    args = p.parse_args()

    body = _fetch(args.url, args.bearer) if args.url else sys.stdin.read()
    samples = list(_parse(body))

    if args.mode == "summary":
        print(mode_summary(samples))
    elif args.mode == "cost":
        print(mode_cost(samples))
    else:
        print(mode_by_operation(samples))
    return 0


if __name__ == "__main__":
    sys.exit(main())
