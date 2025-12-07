/**
 * Domain Entity: Recommendation
 * Clean Architecture - Domain Layer
 */
export enum RecommendationType {
  STRONG_BUY = 'strong_buy',
  BUY = 'buy',
  HOLD = 'hold',
  SELL = 'sell',
  STRONG_SELL = 'strong_sell',
}

export interface Recommendation {
  id: number;
  stockId: number;
  recommendationType: RecommendationType;
  score: number;
  reasoning: string;
  confidence: number;
  createdAt: string;
}

