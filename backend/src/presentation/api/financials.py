"""Fundamentals / financial statements endpoints"""
from fastapi import APIRouter, Depends, HTTPException, status

from src.application.use_cases.get_financials_use_case import GetFinancialsUseCase
from src.domain.services.dcf_valuation_service import DCFValuationService
from src.infrastructure.cache.redis_cache import cache
from src.presentation.api.auth import get_current_user

router = APIRouter()


@router.get("/{symbol}/financials", status_code=status.HTTP_200_OK)
async def get_financials(
    symbol: str,
    current_price: float = 0.0,
    current_user: dict = Depends(get_current_user),
):
    """Get fundamental financial statements + DCF valuation for a stock symbol.

    Pass current_price (market cap in same currency as FCF) to include DCF valuation.
    Results are cached for 1 hour.
    """
    use_case = GetFinancialsUseCase(cache=cache)
    financials = await use_case.execute(symbol)

    if financials is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Financial data not available for {symbol.upper()}",
        )

    result = financials.to_dict()

    if current_price > 0:
        dcf = DCFValuationService.calculate(financials, current_price=current_price)
        result["dcf"] = dcf.to_dict() if dcf else None
    else:
        result["dcf"] = None

    return result
