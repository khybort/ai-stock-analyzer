/**
 * Portfolio Analytics Repository.
 * Wraps /api/v1/wallet/portfolio/analytics — feeds the Portfolio Analytics page.
 */
import { ApiClient } from '../clients/ApiClient';

export interface AllocationSegment {
  label: string;
  pct: number;
  value: number;
  color: string;
}

export interface PortfolioAnalytics {
  totalValue: number;
  totalChangePct: number;
  allocation: AllocationSegment[];
  riskScore: number;
  riskLabel: string;
  volatilityScore: number;
  sharpeRatio: number;
  maxDrawdownPct: number;
  correlationFactor: number;
  diversificationIndex: number;
  positionsCount: number;
}

export class PortfolioAnalyticsRepository {
  constructor(private apiClient: ApiClient) {}

  async getAnalytics(): Promise<PortfolioAnalytics> {
    const res = await this.apiClient.instance.get('/wallet/portfolio/analytics');
    const d = res.data ?? {};
    return {
      totalValue: Number(d.total_value ?? 0),
      totalChangePct: Number(d.total_change_pct ?? 0),
      allocation: (d.allocation ?? []).map((a: Record<string, unknown>) => ({
        label: String(a.label),
        pct: Number(a.pct),
        value: Number(a.value),
        color: String(a.color),
      })),
      riskScore: Number(d.risk_score ?? 0),
      riskLabel: String(d.risk_label ?? 'Moderate'),
      volatilityScore: Number(d.volatility_score ?? 0),
      sharpeRatio: Number(d.sharpe_ratio ?? 0),
      maxDrawdownPct: Number(d.max_drawdown_pct ?? 0),
      correlationFactor: Number(d.correlation_factor ?? 0),
      diversificationIndex: Number(d.diversification_index ?? 0),
      positionsCount: Number(d.positions_count ?? 0),
    };
  }
}
