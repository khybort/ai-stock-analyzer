/**
 * Market Intelligence Repository.
 * Wraps the new /api/v1/market/* endpoints used by the Dashboard hero blocks.
 */
import { ApiClient } from '../clients/ApiClient';

export interface IndexCard {
  symbol: string;
  name: string;
  value: number;
  change: number;
  changePct: number;
  sparkline: number[];
}

export interface SectorHealthCell {
  sector: string;
  changePct: number;
  sentiment: 'bullish' | 'bearish' | 'neutral';
}

export interface IntelligenceSummary {
  phase: string;
  confidencePct: number;
  sentimentScore: number;
  headline: string;
  body: string;
  lastUpdated: string;
}

function toCamelIndex(d: Record<string, unknown>): IndexCard {
  return {
    symbol: String(d.symbol),
    name: String(d.name),
    value: Number(d.value),
    change: Number(d.change),
    changePct: Number(d.change_pct),
    sparkline: Array.isArray(d.sparkline) ? (d.sparkline as number[]) : [],
  };
}

function toCamelSector(d: Record<string, unknown>): SectorHealthCell {
  return {
    sector: String(d.sector),
    changePct: Number(d.change_pct),
    sentiment: (d.sentiment as SectorHealthCell['sentiment']) ?? 'neutral',
  };
}

export class MarketRepository {
  constructor(private apiClient: ApiClient) {}

  async indices(): Promise<IndexCard[]> {
    const res = await this.apiClient.instance.get('/market/indices');
    const items = (res.data?.indices ?? []) as Record<string, unknown>[];
    return items.map(toCamelIndex);
  }

  async sectorHealth(): Promise<SectorHealthCell[]> {
    const res = await this.apiClient.instance.get('/market/sector-health');
    const items = (res.data?.sectors ?? []) as Record<string, unknown>[];
    return items.map(toCamelSector);
  }

  async intelligenceSummary(): Promise<IntelligenceSummary> {
    const res = await this.apiClient.instance.get('/market/intelligence-summary');
    const d = res.data ?? {};
    return {
      phase: String(d.phase ?? ''),
      confidencePct: Number(d.confidence_pct ?? 0),
      sentimentScore: Number(d.sentiment_score ?? 0),
      headline: String(d.headline ?? ''),
      body: String(d.body ?? ''),
      lastUpdated: String(d.last_updated ?? ''),
    };
  }
}
