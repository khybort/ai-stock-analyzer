/**
 * Repository Interface: Stock
 * Clean Architecture - Domain Layer
 */
import { Stock, StockDetail, StockPrice } from '../entities/Stock';

export interface IStockRepository {
  search(query: string, limit?: number): Promise<Stock[]>;
  getBySymbol(symbol: string): Promise<Stock>;
  getDetail(
    symbol: string,
    options?: {
      includeAnalysis?: boolean;
      includeRecommendation?: boolean;
      includeHistory?: boolean;
      historyPeriod?: string;
    }
  ): Promise<StockDetail>;
  getPrice(symbol: string): Promise<StockPrice>;
  getHistory(symbol: string, from: string, to: string): Promise<StockPrice[]>;
}

