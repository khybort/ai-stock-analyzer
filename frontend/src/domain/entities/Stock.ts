/**
 * Domain Entity: Stock
 * Clean Architecture - Domain Layer
 */
export interface Stock {
  id: number;
  symbol: string;
  name: string;
  exchange: string;
  sector?: string;
  industry?: string;
  createdAt: string;
}

export interface StockPrice {
  stockId: number;
  price: number;
  volume: number;
  timestamp: string;
  openPrice?: number;
  highPrice?: number;
  lowPrice?: number;
  closePrice?: number;
}

export interface AutomationStatus {
  autoAnalysisStarted: boolean;
  analysisPending: boolean;
  message?: string;
}

export interface StockDetail extends Stock {
  currentPrice: StockPrice;
  priceChange24h?: number;
  priceChangePercent24h?: number;
  latestAnalysis?: Analysis;
  latestRecommendation?: Recommendation;
  allAnalyses: Analysis[];
  allRecommendations: Recommendation[];
  historicalPrices: HistoricalPrice[];
  marketData?: MarketData;
  updatedAt: string;
  automationStatus?: AutomationStatus;
}

export interface HistoricalPrice {
  timestamp: string;
  price: number;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

export interface MarketData {
  volume: number;
  marketCap?: number;
  peRatio?: number;
}

// Import for type references
import type { Analysis } from './Analysis';
import type { Recommendation } from './Recommendation';

