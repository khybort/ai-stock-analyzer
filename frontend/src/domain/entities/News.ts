/**
 * Domain Entity: News article
 */
export type NewsSentiment = 'positive' | 'neutral' | 'negative';
export type NewsPulseSentiment = 'bullish' | 'neutral' | 'bearish';

export interface NewsArticle {
  id: number;
  stockId: number;
  title: string;
  url: string;
  source: string;
  publishedAt: string;
  summary?: string;
  sentiment: NewsSentiment;
  sentimentScore?: number;
  relevanceScore?: number;
  rawProvider: string;
}

export interface NewsPulse {
  sentiment: NewsPulseSentiment;
  score: number;
  counts: { positive: number; neutral: number; negative: number };
  total: number;
  windowHours: number;
  recentArticles: NewsArticle[];
}
