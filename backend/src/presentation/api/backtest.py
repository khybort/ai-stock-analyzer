"""Backtest API endpoints

POST /api/v1/backtest   — submit a backtest, returns task_id immediately
GET  /api/v1/backtest/{task_id} — poll for status + results
"""
from __future__ import annotations

import logging
from datetime import date
from typing import Any, Dict, List, Optional

from celery.result import AsyncResult
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, field_validator

from src.presentation.middleware.auth import get_current_user

logger = logging.getLogger(__name__)
router = APIRouter()


# ---------------------------------------------------------------------------
# Request / Response schemas
# ---------------------------------------------------------------------------

class BacktestRequest(BaseModel):
    symbol: str = Field(..., min_length=1, max_length=10, description="Ticker symbol, e.g. AAPL")
    strategy: str = Field(..., description="'sma_crossover' or 'rsi'")
    params: Dict[str, Any] = Field(default_factory=dict, description="Strategy parameters")
    start_date: date = Field(..., description="Backtest start date (YYYY-MM-DD)")
    end_date: date = Field(..., description="Backtest end date (YYYY-MM-DD)")

    @field_validator("strategy")
    @classmethod
    def validate_strategy(cls, v: str) -> str:
        allowed = {"sma_crossover", "rsi"}
        if v not in allowed:
            raise ValueError(f"strategy must be one of {allowed}")
        return v

    @field_validator("end_date")
    @classmethod
    def validate_date_range(cls, v: date, info) -> date:
        start = info.data.get("start_date")
        if start and v <= start:
            raise ValueError("end_date must be after start_date")
        return v


class BacktestSubmitResponse(BaseModel):
    task_id: str
    status: str = "pending"
    message: str = "Backtest queued"


class EquityPoint(BaseModel):
    date: str
    equity: float


class BacktestResultPayload(BaseModel):
    symbol: str
    strategy: str
    start_date: str
    end_date: str
    return_pct: float
    max_drawdown_pct: float
    win_rate_pct: float
    num_trades: int
    equity_curve: List[EquityPoint]
    params: Dict[str, Any]


class BacktestStatusResponse(BaseModel):
    task_id: str
    status: str                              # pending | running | completed | failed
    result: Optional[BacktestResultPayload] = None
    error: Optional[str] = None


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post(
    "",
    response_model=BacktestSubmitResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Submit a backtest job",
)
async def submit_backtest(
    request: BacktestRequest,
    current_user: dict = Depends(get_current_user),
):
    """
    Submit a backtest to the Celery worker queue.
    Returns a task_id immediately; poll GET /backtest/{task_id} for results.
    """
    from src.infrastructure.scheduler.tasks import run_backtest_task

    try:
        task = run_backtest_task.delay(
            symbol=request.symbol.upper().strip(),
            strategy=request.strategy,
            params=request.params,
            start_date=request.start_date.isoformat(),
            end_date=request.end_date.isoformat(),
        )
    except Exception as exc:
        logger.error("Failed to queue backtest task: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to queue backtest job",
        )

    return BacktestSubmitResponse(task_id=task.id)


@router.get(
    "/{task_id}",
    response_model=BacktestStatusResponse,
    summary="Poll backtest status / results",
)
async def get_backtest_status(
    task_id: str,
    current_user: dict = Depends(get_current_user),
):
    """
    Poll the status of a previously submitted backtest.

    Status values:
    - `pending`   — queued but not yet started
    - `running`   — Celery worker is executing
    - `completed` — finished; `result` field is populated
    - `failed`    — error; `error` field is populated
    """
    async_result = AsyncResult(task_id)
    celery_state = async_result.state  # PENDING, STARTED, SUCCESS, FAILURE, RETRY

    _state_map = {
        "PENDING": "pending",
        "STARTED": "running",
        "RETRY": "running",
        "SUCCESS": "completed",
        "FAILURE": "failed",
    }
    api_status = _state_map.get(celery_state, "pending")

    if api_status == "completed":
        raw = async_result.result
        if not isinstance(raw, dict):
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Unexpected result format from backtest worker",
            )
        if raw.get("status") == "error":
            return BacktestStatusResponse(
                task_id=task_id,
                status="failed",
                error=raw.get("error", "Unknown error"),
            )
        # Map raw equity_curve list-of-dicts to EquityPoint list
        equity_curve = [
            EquityPoint(date=pt["date"], equity=pt["equity"])
            for pt in raw.get("equity_curve", [])
        ]
        payload = BacktestResultPayload(
            symbol=raw["symbol"],
            strategy=raw["strategy"],
            start_date=raw["start_date"],
            end_date=raw["end_date"],
            return_pct=raw["return_pct"],
            max_drawdown_pct=raw["max_drawdown_pct"],
            win_rate_pct=raw["win_rate_pct"],
            num_trades=raw["num_trades"],
            equity_curve=equity_curve,
            params=raw.get("params", {}),
        )
        return BacktestStatusResponse(
            task_id=task_id, status="completed", result=payload
        )

    if api_status == "failed":
        error_msg = str(async_result.result) if async_result.result else "Task failed"
        return BacktestStatusResponse(
            task_id=task_id, status="failed", error=error_msg
        )

    return BacktestStatusResponse(task_id=task_id, status=api_status)
