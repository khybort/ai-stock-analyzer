/**
 * News Repository — REST client for /news endpoints.
 */
import { ApiClient } from '../clients/ApiClient';
import type { NewsArticle, NewsPulse } from '@/domain/entities/News';

function mapArticle(raw: any): NewsArticle {
  return {
    id: raw.id,
    stockId: raw.stock_id,
    title: raw.title,
    url: raw.url,
    source: raw.source,
    publishedAt: raw.published_at,
    summary: raw.summary ?? undefined,
    sentiment: raw.sentiment,
    sentimentScore: raw.sentiment_score ?? undefined,
    relevanceScore: raw.relevance_score ?? undefined,
    rawProvider: raw.raw_provider,
  };
}

export class NewsRepository {
  constructor(private apiClient: ApiClient) {}

  async getForSymbol(symbol: string, limit = 10): Promise<NewsArticle[]> {
    const response = await this.apiClient.instance.get<any[]>(
      `/news/stocks/${encodeURIComponent(symbol)}`,
      { params: { limit } },
    );
    return response.data.map(mapArticle);
  }

  async getRecent(limit = 20, hours = 24): Promise<NewsArticle[]> {
    const response = await this.apiClient.instance.get<any[]>('/news/recent', {
      params: { limit, hours },
    });
    return response.data.map(mapArticle);
  }

  async getPulse(hours = 24, previewLimit = 5): Promise<NewsPulse> {
    const response = await this.apiClient.instance.get<any>('/news/pulse', {
      params: { hours, preview_limit: previewLimit },
    });
    const raw = response.data;
    return {
      sentiment: raw.sentiment,
      score: raw.score,
      counts: raw.counts,
      total: raw.total,
      windowHours: raw.window_hours,
      recentArticles: (raw.recent_articles || []).map(mapArticle),
    };
  }

  async triggerFetch(symbol: string, includeBrave = true): Promise<{ taskId: string }> {
    const response = await this.apiClient.instance.post<any>(
      `/news/stocks/${encodeURIComponent(symbol)}/fetch`,
      { include_brave: includeBrave },
    );
    return { taskId: response.data.task_id };
  }
}
