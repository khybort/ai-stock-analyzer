/**
 * AI Prediction Repository — wraps /stocks/{symbol}/ai-prediction.
 */
import { ApiClient } from '../clients/ApiClient';

export interface AIPrediction {
  symbol: string;
  outlook: 'bullish' | 'bearish' | 'neutral';
  confidencePct: number;
  targetPrice: number;
  horizonDays: number;
  riskScore: number;
  riskLabel: string;
  reasoning: string;
  modelVersion: string;
  lastUpdated: string;
}

export class AIPredictionRepository {
  constructor(private apiClient: ApiClient) {}

  async getPrediction(symbol: string): Promise<AIPrediction> {
    const res = await this.apiClient.instance.get(`/stocks/${encodeURIComponent(symbol)}/ai-prediction`);
    const d = res.data ?? {};
    return {
      symbol: String(d.symbol ?? symbol),
      outlook: (d.outlook as AIPrediction['outlook']) ?? 'neutral',
      confidencePct: Number(d.confidence_pct ?? 0),
      targetPrice: Number(d.target_price ?? 0),
      horizonDays: Number(d.horizon_days ?? 0),
      riskScore: Number(d.risk_score ?? 0),
      riskLabel: String(d.risk_label ?? ''),
      reasoning: String(d.reasoning ?? ''),
      modelVersion: String(d.model_version ?? ''),
      lastUpdated: String(d.last_updated ?? ''),
    };
  }
}
