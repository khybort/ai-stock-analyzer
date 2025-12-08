/**
 * Stock Repository Implementation
 * Clean Architecture - Infrastructure Layer
 */
import { IStockRepository } from '@/domain/repositories/IStockRepository';
import { Stock, StockDetail, StockPrice, HistoricalPrice } from '@/domain/entities/Stock';
import { ApiClient } from '../clients/ApiClient';

// Helper to transform snake_case API response to camelCase
function transformStock(data: any): Stock {
  return {
    id: data.id,
    symbol: data.symbol,
    name: data.name,
    exchange: data.exchange,
    sector: data.sector,
    industry: data.industry,
    createdAt: data.created_at,
  };
}

function transformStockPrice(data: any): StockPrice | undefined {
  if (!data) return undefined;
  return {
    stockId: data.stock_id,
    price: parseFloat(data.price),
    volume: data.volume,
    timestamp: data.timestamp,
    openPrice: data.open_price ? parseFloat(data.open_price) : undefined,
    highPrice: data.high_price ? parseFloat(data.high_price) : undefined,
    lowPrice: data.low_price ? parseFloat(data.low_price) : undefined,
    closePrice: data.close_price ? parseFloat(data.close_price) : undefined,
  };
}

function transformHistoricalPrice(data: any): HistoricalPrice {
  return {
    timestamp: data.timestamp,
    price: data.price,
    open: data.open,
    high: data.high,
    low: data.low,
    close: data.close,
    volume: data.volume,
  };
}

function transformAnalysis(data: any): any {
  if (!data) return undefined;
  return {
    id: data.id,
    stockId: data.stock_id,
    userId: data.user_id,
    analysisType: data.analysis_type,
    status: data.status,
    result: data.result,
    confidence: data.confidence ? parseFloat(data.confidence) : undefined,
    createdAt: data.created_at,
    completedAt: data.completed_at,
  };
}

function transformRecommendation(data: any): any {
  if (!data) return undefined;
  return {
    id: data.id,
    stockId: data.stock_id,
    stockSymbol: data.stock_symbol,
    stockName: data.stock_name,
    recommendationType: data.recommendation_type,
    score: data.score ? parseFloat(data.score) : undefined,
    reasoning: data.reasoning,
    confidence: data.confidence ? parseFloat(data.confidence) : undefined,
    createdAt: data.created_at,
  };
}

function transformStockDetail(data: any): StockDetail {
  return {
    ...transformStock(data.stock),
    currentPrice: transformStockPrice(data.current_price) as StockPrice,
    priceChange24h: data.price_change_24h ? parseFloat(data.price_change_24h) : undefined,
    priceChangePercent24h: data.price_change_percent_24h ? parseFloat(data.price_change_percent_24h) : undefined,
    latestAnalysis: transformAnalysis(data.latest_analysis),
    latestRecommendation: transformRecommendation(data.latest_recommendation),
    allAnalyses: (data.all_analyses || []).map(transformAnalysis),
    allRecommendations: (data.all_recommendations || []).map(transformRecommendation),
    historicalPrices: (data.historical_prices || []).map(transformHistoricalPrice),
    marketData: data.market_data ? {
      volume: data.market_data.volume,
      marketCap: data.market_data.market_cap,
      peRatio: data.market_data.pe_ratio,
    } : undefined,
    updatedAt: data.updated_at,
    automationStatus: data.automation_status ? {
      autoAnalysisStarted: data.automation_status.auto_analysis_started,
      analysisPending: data.automation_status.analysis_pending,
      message: data.automation_status.message,
    } : undefined,
  };
}

export class StockRepository implements IStockRepository {
  constructor(private apiClient: ApiClient) {}

  async search(query: string, limit: number = 10): Promise<Stock[]> {
    const response = await this.apiClient.instance.get('/stocks/search', {
      params: { q: query, limit },
    });
    return (response.data.stocks || []).map(transformStock);
  }

  async getBySymbol(symbol: string): Promise<Stock> {
    const response = await this.apiClient.instance.get(`/stocks/${symbol}`);
    return transformStock(response.data);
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
    
    const response = await this.apiClient.instance.get(`/stocks/${symbol}/detail`, {
      params,
    });
    return transformStockDetail(response.data);
  }

  async getPrice(symbol: string): Promise<StockPrice> {
    const response = await this.apiClient.instance.get(`/stocks/${symbol}/price`);
    return transformStockPrice(response.data) as StockPrice;
  }

  async getHistory(symbol: string, from: string, to: string): Promise<StockPrice[]> {
    const response = await this.apiClient.instance.get(`/stocks/${symbol}/history`, {
      params: { from, to },
    });
    return (response.data || []).map(transformStockPrice);
  }
}

