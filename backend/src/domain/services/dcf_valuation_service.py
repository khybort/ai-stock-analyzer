"""DCF (Discounted Cash Flow) valuation service"""
import logging
from typing import Optional
from src.domain.entities.financials import Financials, DCFResult

logger = logging.getLogger(__name__)

_WACC = 0.09
_TERMINAL_GROWTH = 0.025
_YEARS = 5
_FCF_GROWTH = 0.05


class DCFValuationService:
    @staticmethod
    def calculate(
        financials: Financials,
        current_price: float,
        wacc: float = _WACC,
        terminal_growth: float = _TERMINAL_GROWTH,
        years: int = _YEARS,
    ) -> Optional[DCFResult]:
        """Compute DCF enterprise value from trailing FCF history.

        Returns None if insufficient FCF data is available.
        """
        # Find most recent positive FCF
        base_fcf = None
        for stmt in sorted(financials.statements, key=lambda s: s.year, reverse=True):
            if stmt.free_cash_flow is not None and stmt.free_cash_flow > 0:
                base_fcf = stmt.free_cash_flow
                break

        if base_fcf is None:
            logger.debug("No positive FCF found for %s; skipping DCF", financials.symbol)
            return None

        if wacc <= terminal_growth:
            logger.warning("WACC <= terminal growth for %s; DCF undefined", financials.symbol)
            return None

        # Project FCF for `years` periods
        pv_sum = 0.0
        fcf = base_fcf
        for i in range(1, years + 1):
            fcf *= (1 + _FCF_GROWTH)
            pv_sum += fcf / (1 + wacc) ** i

        # Terminal value (Gordon Growth Model)
        terminal_fcf = fcf * (1 + terminal_growth)
        terminal_value = terminal_fcf / (wacc - terminal_growth)
        pv_terminal = terminal_value / (1 + wacc) ** years

        enterprise_value = pv_sum + pv_terminal

        # intrinsic_value is the DCF enterprise value in the same currency units as
        # the FCF inputs.  current_price is treated as the current market cap for the
        # purpose of computing upside (i.e. both quantities are on an absolute scale).
        intrinsic_value = enterprise_value
        upside_pct = ((intrinsic_value - current_price) / current_price) * 100

        return DCFResult(
            intrinsic_value=round(intrinsic_value, 2),
            current_price=round(current_price, 2),
            upside_pct=round(upside_pct, 2),
            wacc=wacc,
            terminal_growth=terminal_growth,
            years_projected=years,
        )
