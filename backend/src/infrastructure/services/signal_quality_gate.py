"""Quality gate for system-generated signals.

Pure validation rules — does this candidate signal qualify to be persisted
and surfaced on dashboards? No I/O.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import List, Optional

from src.domain.entities.recommendation import Recommendation, RecommendationType
from src.domain.services.signal_scoring import SignalEvaluation


# Common leveraged / inverse ETFs — reject because indicators on these
# are meaningless (3x daily reset rebalance, decay).
LEVERAGED_ETF_BLACKLIST = frozenset(
    {
        "TQQQ",
        "SQQQ",
        "SOXL",
        "SOXS",
        "UPRO",
        "SPXU",
        "TNA",
        "TZA",
        "SPXL",
        "SPXS",
        "FAS",
        "FAZ",
        "LABU",
        "LABD",
        "FNGU",
        "FNGD",
        "BULZ",
        "BERZ",
        "UVXY",
        "SVXY",
        "VXX",
        "TMF",
        "TMV",
    }
)


@dataclass
class GateResult:
    passed: bool
    reason: Optional[str] = None


def evaluate_gate(
    symbol: str,
    evaluation: SignalEvaluation,
    *,
    current_price: Optional[float],
    avg_volume_30d: Optional[float],
    history_length_days: int,
    recent_same_direction_recs: List[Recommendation],
    min_confidence: float,
    min_price: float,
    min_avg_volume: int,
    cooldown_hours: int,
) -> GateResult:
    """Return GateResult(passed=True) only if all rules pass."""
    if not evaluation.is_emittable:
        return GateResult(False, "not_emittable")

    if symbol.upper() in LEVERAGED_ETF_BLACKLIST:
        return GateResult(False, "leveraged_etf_blacklisted")

    if current_price is None or current_price < min_price:
        return GateResult(False, f"price_below_minimum ({current_price})")

    if avg_volume_30d is None or avg_volume_30d < min_avg_volume:
        return GateResult(False, f"volume_below_minimum ({avg_volume_30d})")

    if history_length_days < 90:
        return GateResult(False, f"insufficient_history ({history_length_days}d)")

    if evaluation.confidence < min_confidence:
        return GateResult(False, f"confidence_below_threshold ({evaluation.confidence:.2f})")

    # Cooldown: no same-direction system recommendation within window
    cutoff = datetime.utcnow() - timedelta(hours=cooldown_hours)
    same_dir_types = {
        "buy": {RecommendationType.BUY, RecommendationType.STRONG_BUY},
        "sell": {RecommendationType.SELL, RecommendationType.STRONG_SELL},
    }.get(evaluation.direction, set())

    for rec in recent_same_direction_recs:
        created = rec.created_at
        if created.tzinfo is not None:
            created = created.replace(tzinfo=None)
        if created >= cutoff and rec.recommendation_type in same_dir_types:
            return GateResult(False, "cooldown_active")

    return GateResult(True)
