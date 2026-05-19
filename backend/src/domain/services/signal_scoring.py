"""Deterministic signal scoring.

Pure functions: indicator snapshot in → direction/strength/confidence out.
No I/O, no LLM. Side-effect-free so unit-testable in isolation.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

from src.domain.entities.recommendation import RecommendationType


@dataclass(frozen=True)
class TechnicalSnapshot:
    """Snapshot of all indicator readings for a single symbol at evaluation time."""

    rsi: Optional[float] = None
    macd_signal: Optional[str] = None  # "bullish_cross" | "bearish_cross" | None
    bb_position: Optional[str] = None  # "lower" | "upper" | "middle" | None
    sma50: Optional[float] = None
    sma200: Optional[float] = None
    current_price: Optional[float] = None
    avg_volume_30d: Optional[float] = None
    current_volume: Optional[float] = None
    news_sentiment_score_24h: Optional[float] = None  # -1..1


@dataclass
class SignalEvaluation:
    direction: Optional[str]  # "buy" | "sell" | None
    strength_score: float  # 0..100
    confidence: float  # 0..1
    recommendation_type: RecommendationType
    reasoning_parts: List[str] = field(default_factory=list)
    is_emittable: bool = False  # False if HOLD / no direction


def score_signal(snapshot: TechnicalSnapshot) -> SignalEvaluation:
    """Deterministic scoring of a TechnicalSnapshot.

    Returns a SignalEvaluation with direction/strength/confidence/type. Pure.
    """
    direction_score = 0.0
    confirmations_buy = 0
    confirmations_sell = 0
    parts: List[str] = []

    # RSI
    if snapshot.rsi is not None:
        if snapshot.rsi < 30:
            direction_score += 12
            confirmations_buy += 1
            parts.append(f"RSI oversold ({snapshot.rsi:.1f})")
        elif snapshot.rsi > 70:
            direction_score -= 12
            confirmations_sell += 1
            parts.append(f"RSI overbought ({snapshot.rsi:.1f})")

    # MACD crossover signal
    if snapshot.macd_signal == "bullish_cross":
        direction_score += 8
        confirmations_buy += 1
        parts.append("MACD bullish crossover")
    elif snapshot.macd_signal == "bearish_cross":
        direction_score -= 8
        confirmations_sell += 1
        parts.append("MACD bearish crossover")

    # Bollinger band touch (mean reversion)
    if snapshot.bb_position == "lower":
        direction_score += 6
        confirmations_buy += 1
        parts.append("touching lower Bollinger band")
    elif snapshot.bb_position == "upper":
        direction_score -= 6
        confirmations_sell += 1
        parts.append("touching upper Bollinger band")

    # Long-term SMA alignment
    if (
        snapshot.sma50 is not None
        and snapshot.sma200 is not None
        and snapshot.current_price is not None
    ):
        if snapshot.current_price > snapshot.sma50 > snapshot.sma200:
            direction_score += 6
            confirmations_buy += 1
            parts.append("price > SMA50 > SMA200 (golden trend)")
        elif snapshot.current_price < snapshot.sma50 < snapshot.sma200:
            direction_score -= 6
            confirmations_sell += 1
            parts.append("price < SMA50 < SMA200 (death trend)")

    # Volume confirmation (adds magnitude in the existing direction)
    if (
        snapshot.current_volume is not None
        and snapshot.avg_volume_30d
        and snapshot.avg_volume_30d > 0
    ):
        ratio = snapshot.current_volume / snapshot.avg_volume_30d
        if ratio > 1.5 and direction_score != 0:
            sign = 1 if direction_score > 0 else -1
            direction_score += 4 * sign
            parts.append(f"volume {ratio:.1f}x avg confirms")

    # News sentiment alignment
    news_aligns = False
    if (
        snapshot.news_sentiment_score_24h is not None
        and abs(snapshot.news_sentiment_score_24h) > 0.15
    ):
        if direction_score > 0 and snapshot.news_sentiment_score_24h > 0:
            direction_score += 10
            news_aligns = True
            parts.append(f"news sentiment {snapshot.news_sentiment_score_24h:+.2f} aligns")
        elif direction_score < 0 and snapshot.news_sentiment_score_24h < 0:
            direction_score -= 10
            news_aligns = True
            parts.append(f"news sentiment {snapshot.news_sentiment_score_24h:+.2f} aligns")
        elif direction_score != 0:
            sign = 1 if direction_score > 0 else -1
            direction_score -= 8 * sign
            parts.append(f"news sentiment {snapshot.news_sentiment_score_24h:+.2f} opposes")

    # Conflict detection: same-symbol has both buy and sell confirmations
    has_conflict = confirmations_buy > 0 and confirmations_sell > 0

    # Final direction
    if direction_score >= 8:
        direction: Optional[str] = "buy"
    elif direction_score <= -8:
        direction = "sell"
    else:
        direction = None

    # Strength: |direction_score| mapped to 0-100. max_raw=22 means a strong
    # single-indicator setup (RSI extreme + news alignment = 22) yields ~100
    # strength, while RSI alone (12) → ~55 (HOLD), and RSI + 1 confirmation
    # (e.g. + MACD = 20) → ~90 strength (BUY/STRONG_BUY territory).
    max_raw = 22.0
    raw_strength = min(abs(direction_score), max_raw)
    strength_score = (raw_strength / max_raw) * 100.0

    # Confidence
    confidence = 0.5
    aligned = (
        confirmations_buy
        if direction == "buy"
        else confirmations_sell
        if direction == "sell"
        else 0
    )
    confidence += 0.10 * min(aligned, 4)
    if news_aligns:
        confidence += 0.10
    if has_conflict:
        confidence -= 0.15
        strength_score -= 15
        parts.append("conflicting indicators (penalty applied)")

    confidence = max(0.05, min(0.95, confidence))
    strength_score = max(0.0, min(100.0, strength_score))

    # Map to RecommendationType
    if direction is None:
        rec_type = RecommendationType.HOLD
        is_emittable = False
    elif strength_score >= 80:
        rec_type = (
            RecommendationType.STRONG_BUY if direction == "buy" else RecommendationType.STRONG_SELL
        )
        is_emittable = True
    elif strength_score >= 60:
        rec_type = RecommendationType.BUY if direction == "buy" else RecommendationType.SELL
        is_emittable = True
    else:
        rec_type = RecommendationType.HOLD
        is_emittable = False

    return SignalEvaluation(
        direction=direction,
        strength_score=strength_score,
        confidence=confidence,
        recommendation_type=rec_type,
        reasoning_parts=parts,
        is_emittable=is_emittable,
    )


def build_reasoning(evaluation: SignalEvaluation) -> str:
    """Convert reasoning_parts to a single human-readable sentence."""
    direction_label = evaluation.recommendation_type.value.replace("_", " ").upper()
    if not evaluation.reasoning_parts:
        return f"{direction_label}: no significant signals detected."
    return f"{direction_label}: " + "; ".join(evaluation.reasoning_parts) + "."
