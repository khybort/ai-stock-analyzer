"""Tests for Financials domain entity"""
from datetime import date

from src.domain.entities.financials import DCFResult, Financials, FinancialStatement


def test_financial_statement_fields():
    stmt = FinancialStatement(
        year=2023,
        revenue=383285000000,
        net_income=96995000000,
        operating_cash_flow=110543000000,
        free_cash_flow=99584000000,
        total_assets=352583000000,
        total_debt=109615000000,
        cash_and_equivalents=29965000000,
    )
    assert stmt.year == 2023
    assert stmt.free_cash_flow == 99584000000


def test_financials_to_dict():
    stmt = FinancialStatement(
        year=2023,
        revenue=383285000000,
        net_income=96995000000,
        operating_cash_flow=110543000000,
        free_cash_flow=99584000000,
        total_assets=352583000000,
        total_debt=109615000000,
        cash_and_equivalents=29965000000,
    )
    fin = Financials(symbol="AAPL", statements=[stmt], updated_at=date(2026, 4, 24))
    d = fin.to_dict()
    assert d["symbol"] == "AAPL"
    assert len(d["statements"]) == 1
    assert d["statements"][0]["year"] == 2023
    assert d["statements"][0]["free_cash_flow"] == 99584000000


def test_dcf_result_fields():
    dcf = DCFResult(
        intrinsic_value=185.50,
        current_price=170.00,
        upside_pct=9.12,
        wacc=0.09,
        terminal_growth=0.025,
        years_projected=5,
    )
    assert dcf.intrinsic_value == 185.50
    assert dcf.upside_pct == 9.12


def test_financials_symbol_normalised_to_uppercase():
    fin = Financials(symbol="aapl", statements=[])
    assert fin.symbol == "AAPL"


def test_dcf_result_round_trip():
    dcf = DCFResult(
        intrinsic_value=185.50,
        current_price=170.00,
        upside_pct=9.12,
        wacc=0.09,
        terminal_growth=0.025,
        years_projected=5,
    )
    d = dcf.to_dict()
    dcf2 = DCFResult.from_dict(d)
    assert dcf2.intrinsic_value == round(185.50, 2)
    assert dcf2.years_projected == 5
