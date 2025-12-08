/**
 * Stock Repository Implementation
 * Clean Architecture - Infrastructure Layer
 */
import { IStockRepository } from '@/domain/repositories/IStockRepository';
import { Stock, StockDetail, StockPrice } from '@/domain/entities/Stock';
import { ApiClient } from '../clients/ApiClient';

export class StockRepository implements IStockRepository {
  constructor(private apiClient: ApiClient) {}

  async search(query: string, limit: number = 10): Promise<Stock[]> {
    const response = await this.apiClient.instance.get('/api/v1/stocks/search', {
      params: { q: query, limit },
    });
    return response.data.stocks || [];
  }

  async getBySymbol(symbol: string): Promise<Stock> {
    const response = await this.apiClient.instance.get(`/api/v1/stocks/${symbol}`);
    return response.data;
  }

  async getDetail(
    symbol: string,
    options?: {
      includeAnalysis?: boolean;
      includeRecommendation?: boolean;
      includeHistory?: boolean;
      historyPeriod?: string;
    }
  ): Promise<StockDetail> {
    // Convert camelCase to snake_case for API
    const params: Record<string, any> = {};
    if (options?.includeAnalysis !== undefined) params.include_analysis = options.includeAnalysis;
    if (options?.includeRecommendation !== undefined) params.include_recommendation = options.includeRecommendation;
    if (options?.includeHistory !== undefined) params.include_history = options.includeHistory;
    if (options?.historyPeriod !== undefined) params.history_period = options.historyPeriod;
    
    const response = await this.apiClient.instance.get(`/api/v1/stocks/${symbol}/detail`, {
      params,
    });
    return response.data;
  }

  async getPrice(symbol: string): Promise<StockPrice> {
    const response = await this.apiClient.instance.get(`/api/v1/stocks/${symbol}/price`);
    return response.data;
  }

  async getHistory(symbol: string, from: string, to: string): Promise<StockPrice[]> {
    const response = await this.apiClient.instance.get(`/api/v1/stocks/${symbol}/history`, {
      params: { from, to },
    });
    return response.data;
  }
}

