export interface FinancialStatement {
  year: number;
  revenue: number | null;
  net_income: number | null;
  operating_cash_flow: number | null;
  free_cash_flow: number | null;
  total_assets: number | null;
  total_debt: number | null;
  cash_and_equivalents: number | null;
}

export interface DCFResult {
  intrinsic_value: number;
  current_price: number;
  upside_pct: number;
  wacc: number;
  terminal_growth: number;
  years_projected: number;
}

export interface FinancialsData {
  symbol: string;
  statements: FinancialStatement[];
  dcf: DCFResult | null;
  updated_at: string;
}
