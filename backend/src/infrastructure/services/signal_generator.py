"""Signal generator — orchestrates discovery + per-symbol evaluation.

Public entrypoints (used by celery tasks):
- discover_candidates(session) -> list[str]   union of universe sources
- evaluate_symbol(session, symbol) -> Optional[Recommendation]
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta
from decimal import Decimal
from typing import List, Optional, Tuple

from sqlalchemy.ext.asyncio import AsyncSession

from src.config import settings
from src.domain.entities.recommendation import Recommendation
from src.domain.entities.stock import Stock
from src.domain.services.signal_scoring import (
    SignalEvaluation,
    TechnicalSnapshot,
    build_reasoning,
    score_signal,
)
from src.domain.value_objects.symbol import Symbol
from src.infrastructure.database.repositories.news_repository import NewsRepository
from src.infrastructure.database.repositories.recommendation_repository import (
    RecommendationRepository,
)
from src.infrastructure.database.repositories.stock_repository import StockRepository
from src.infrastructure.external.market_screener import market_screener
from src.infrastructure.external.stock_data_factory import get_stock_data_client
from src.infrastructure.services.signal_quality_gate import GateResult, evaluate_gate
from src.infrastructure.services.technical_analysis import TechnicalAnalysisService

logger = logging.getLogger(__name__)


async def discover_candidates(session: AsyncSession) -> List[str]:
    """Build the discovery universe: dynamic list ∪ Yahoo screeners."""
    # Yahoo-based broad universe
    yahoo_symbols = await market_screener.discover_universe(
        target=settings.SIGNAL_UNIVERSE_TARGET_SIZE,
    )

    # Union with already-known dynamic list (positions, recently viewed, sectors)
    from src.infrastructure.scheduler.tasks import get_dynamic_stock_list

    try:
        dynamic = await get_dynamic_stock_list(session)
    except Exception as e:
        logger.warning(f"get_dynamic_stock_list failed: {e}")
        dynamic = []

    seen: set[str] = set()
    ordered: List[str] = []
    for sym in yahoo_symbols + dynamic:
        s = (sym or "").upper().strip()
        if s and s not in seen:
            seen.add(s)
            ordered.append(s)
        if len(ordered) >= settings.SIGNAL_UNIVERSE_TARGET_SIZE:
            break
    return ordered


def _macd_signal_from_history(prices: List[float]) -> Optional[str]:
    """Inspect last few histogram values for a zero-crossing signal."""
    if len(prices) < 35:
        return None
    # Calculate MACD histogram for the recent window
    hist_series: List[float] = []
    for i in range(30, len(prices) + 1):
        slice_ = prices[:i]
        macd = TechnicalAnalysisService.calculate_macd(slice_)
        if macd is None:
            continue
        hist_series.append(macd["histogram"])
    if len(hist_series) < 5:
        return None
    last = hist_series[-1]
    prev_min5 = min(hist_series[-5:-1]) if len(hist_series) >= 5 else hist_series[0]
    prev_max5 = max(hist_series[-5:-1]) if len(hist_series) >= 5 else hist_series[0]
    # Bullish cross: histogram now positive, was negative in window
    if last > 0 and prev_min5 < 0:
        return "bullish_cross"
    if last < 0 and prev_max5 > 0:
        return "bearish_cross"
    return None


def _bb_position(price: float, bb: dict) -> str:
    upper = bb.get("upper")
    lower = bb.get("lower")
    if upper is None or lower is None:
        return "middle"
    if price <= lower:
        return "lower"
    if price >= upper:
        return "upper"
    return "middle"


async def _news_sentiment_score_24h(news_repo: NewsRepository, stock_id: int) -> Optional[float]:
    """Aggregate news sentiment across last 24h for a stock.

    Returns a signed score in [-1, 1]: (positive - negative) / total.
    None when no news available.
    """
    since = datetime.utcnow() - timedelta(hours=24)
    counts = await news_repo.count_by_sentiment([stock_id], since=since)
    total = sum(counts.values())
    if total == 0:
        return None
    return (counts["positive"] - counts["negative"]) / total


async def _ensure_stock(session: AsyncSession, symbol: str) -> Optional[Stock]:
    """Return Stock from DB, creating it from Yahoo info if missing."""
    stock_repo = StockRepository(session)
    try:
        existing = await stock_repo.get_by_symbol(Symbol(symbol))
    except ValueError:
        logger.debug(f"Invalid symbol: {symbol}")
        return None
    if existing and existing.id:
        return existing

    yahoo = get_stock_data_client()
    info = await yahoo.get_stock_info(symbol)
    if not info or not info.get("symbol"):
        return None
    stock = Stock(
        id=None,
        symbol=info.get("symbol", symbol).upper(),
        name=info.get("name") or symbol,
        exchange=info.get("exchange") or "NASDAQ",
        sector=info.get("sector"),
        industry=info.get("industry"),
    )
    try:
        created = await stock_repo.create(stock)
        await session.commit()
        return created
    except Exception as e:
        logger.debug(f"Failed to create stock {symbol}: {e}")
        await session.rollback()
        return None


async def evaluate_symbol(
    session: AsyncSession, symbol: str
) -> Tuple[Optional[Recommendation], GateResult, Optional[SignalEvaluation]]:
    """Compute and (if it passes the gate) persist a system signal for `symbol`.

    Returns (recommendation_or_None, gate_result, evaluation_or_None) so callers
    can log gated reasons.
    """
    stock = await _ensure_stock(session, symbol)
    if stock is None:
        return None, GateResult(False, "stock_not_found"), None

    yahoo = get_stock_data_client()
    # Fetch 1y so SMA200 has enough data; falls back gracefully when shorter.
    history = await yahoo.get_historical_data(symbol, "1y", "1d")
    if not history or len(history) < 90:
        return None, GateResult(False, "insufficient_history"), None

    prices = [float(h["close"]) for h in history if h.get("close")]
    volumes = [int(h.get("volume", 0) or 0) for h in history]
    if len(prices) < 90:
        return None, GateResult(False, "insufficient_price_data"), None

    current_price = prices[-1]
    current_volume = volumes[-1] if volumes else None
    avg_volume_30d = (sum(volumes[-30:]) / 30) if len(volumes) >= 30 else None

    rsi = TechnicalAnalysisService.calculate_rsi(prices)
    macd_signal = _macd_signal_from_history(prices)
    bb = TechnicalAnalysisService.calculate_bollinger_bands(prices)
    bb_position = _bb_position(current_price, bb) if bb else None
    sma50 = TechnicalAnalysisService.calculate_moving_average(prices, 50)
    sma200 = (
        TechnicalAnalysisService.calculate_moving_average(prices, 200)
        if len(prices) >= 200
        else None
    )

    news_repo = NewsRepository(session)
    news_score = await _news_sentiment_score_24h(news_repo, stock.id)

    snapshot = TechnicalSnapshot(
        rsi=rsi,
        macd_signal=macd_signal,
        bb_position=bb_position,
        sma50=sma50,
        sma200=sma200,
        current_price=current_price,
        avg_volume_30d=avg_volume_30d,
        current_volume=current_volume,
        news_sentiment_score_24h=news_score,
    )
    evaluation = score_signal(snapshot)

    # Cooldown: look up recent system recommendations for this stock
    rec_repo = RecommendationRepository(session)
    recent_recs = await rec_repo.get_by_stock_id(stock.id, limit=10)
    system_recent = [r for r in recent_recs if r.user_id is None]

    gate = evaluate_gate(
        symbol=symbol,
        evaluation=evaluation,
        current_price=current_price,
        avg_volume_30d=avg_volume_30d,
        history_length_days=len(prices),
        recent_same_direction_recs=system_recent,
        min_confidence=settings.SIGNAL_MIN_CONFIDENCE,
        min_price=settings.SIGNAL_MIN_PRICE,
        min_avg_volume=settings.SIGNAL_MIN_AVG_VOLUME,
        cooldown_hours=settings.SIGNAL_COOLDOWN_HOURS,
    )

    if not gate.passed:
        return None, gate, evaluation

    reasoning = build_reasoning(evaluation)

    recommendation = Recommendation(
        id=None,
        stock_id=stock.id,
        user_id=None,  # system recommendation
        recommendation_type=evaluation.recommendation_type,
        score=Decimal(str(round(evaluation.strength_score, 2))),
        reasoning=reasoning,
        confidence=Decimal(str(round(evaluation.confidence, 4))),
    )

    created = await rec_repo.create(recommendation)
    await session.commit()
    return created, gate, evaluation
