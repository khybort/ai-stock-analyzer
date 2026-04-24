"""Tests for DCFValuationService"""
from src.domain.services.dcf_valuation_service import DCFValuationService
from src.domain.entities.financials import FinancialStatement, Financials, DCFResult


def _make_financials(fcfs: list) -> Financials:
    statements = [
        FinancialStatement(year=2023 - i, free_cash_flow=fcf)
        for i, fcf in enumerate(fcfs)
    ]
    return Financials(symbol="AAPL", statements=statements)


def test_dcf_returns_dcf_result():
    # FCF ~$99B; pass market cap of $1.5T (same absolute USD units as FCF)
    fin = _make_financials([99_000_000_000, 90_000_000_000, 80_000_000_000])
    result = DCFValuationService.calculate(fin, current_price=1_500_000_000_000)
    assert isinstance(result, DCFResult)
    assert result.intrinsic_value > 0
    assert result.wacc == 0.09
    assert result.terminal_growth == 0.025
    assert result.years_projected == 5


def test_dcf_upside_positive_when_undervalued():
    # Large FCF ($500B) vs small market cap ($100B) → DCF EV >> market cap → positive upside
    fin = _make_financials([500_000_000_000])
    result = DCFValuationService.calculate(fin, current_price=100_000_000_000)
    assert result.upside_pct > 0


def test_dcf_returns_none_when_no_fcf():
    fin = Financials(symbol="AAPL", statements=[FinancialStatement(year=2023)])
    result = DCFValuationService.calculate(fin, current_price=1_500_000_000_000)
    assert result is None


def test_dcf_uses_most_recent_fcf_as_base():
    fin = _make_financials([100_000_000_000, 50_000_000_000])
    result_a = DCFValuationService.calculate(fin, current_price=1_500_000_000_000)
    # If base FCF is larger, intrinsic value should be larger
    fin_higher = _make_financials([200_000_000_000, 50_000_000_000])
    result_b = DCFValuationService.calculate(fin_higher, current_price=1_500_000_000_000)
    assert result_b.intrinsic_value > result_a.intrinsic_value


def test_dcf_returns_none_when_wacc_leq_terminal_growth():
    fin = _make_financials([99_000_000_000])
    result = DCFValuationService.calculate(
        fin, current_price=1_500_000_000_000, wacc=0.02, terminal_growth=0.03
    )
    assert result is None
