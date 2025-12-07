/**
 * Domain Entity: Analysis
 * Clean Architecture - Domain Layer
 */
export enum AnalysisType {
  TECHNICAL = 'technical',
  FUNDAMENTAL = 'fundamental',
  SENTIMENT = 'sentiment',
  COMPREHENSIVE = 'comprehensive',
}

// Re-export LLMProvider from ApiKey for convenience
export { LLMProvider } from './ApiKey';

export enum AnalysisStatus {
  PENDING = 'pending',
  IN_PROGRESS = 'in_progress',
  COMPLETED = 'completed',
  FAILED = 'failed',
}

export interface Analysis {
  id: number;
  stockId: number;
  userId: number;
  analysisType: AnalysisType;
  status: AnalysisStatus;
  result?: AnalysisResult;
  confidence?: number;
  createdAt: string;
  completedAt?: string;
}

export interface AnalysisResult {
  technical?: TechnicalAnalysis;
  fundamental?: FundamentalAnalysis;
  sentiment?: SentimentAnalysis;
  overallScore?: number;
  recommendation?: string;
  summary?: string;
}

export interface TechnicalAnalysis {
  indicators: Record<string, number>;
  trend: 'bullish' | 'bearish' | 'neutral';
  support?: number;
  resistance?: number;
}

export interface FundamentalAnalysis {
  peRatio?: number;
  earningsPerShare?: number;
  revenue?: number;
  profitMargin?: number;
  debtToEquity?: number;
}

export interface SentimentAnalysis {
  score: number;
  sources: string[];
  newsCount?: number;
}

