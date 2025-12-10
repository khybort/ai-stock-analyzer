/**
 * Watchlist Repository Implementation
 * Clean Architecture - Infrastructure Layer
 */
import { ApiClient } from '../clients/ApiClient';

export interface WatchlistItem {
  id: number;
  userId: number;
  stockId: number;
  stockSymbol?: string;
  stockName?: string;
  createdAt: string;
}

export interface WatchlistCheckResponse {
  stockId: number;
  inWatchlist: boolean;
}

export interface WatchlistCountResponse {
  count: number;
}

export class WatchlistRepository {
  constructor(private apiClient: ApiClient) {}

  async addToWatchlist(stockId: number): Promise<WatchlistItem> {
    const response = await this.apiClient.instance.post<any>('/watchlist', {
      stock_id: stockId,
    });
    // Map backend response (snake_case) to frontend interface (camelCase)
    return {
      id: response.data.id,
      userId: response.data.user_id,
      stockId: response.data.stock_id,
      stockSymbol: response.data.stock_symbol,
      stockName: response.data.stock_name,
      createdAt: response.data.created_at,
    };
  }

  async removeFromWatchlist(stockId: number): Promise<void> {
    await this.apiClient.instance.delete(`/watchlist/${stockId}`);
  }

  async getWatchlist(limit: number = 50, offset: number = 0): Promise<WatchlistItem[]> {
    const response = await this.apiClient.instance.get<any[]>('/watchlist', {
      params: { limit, offset },
    });
    // Map backend response (snake_case) to frontend interface (camelCase)
    return response.data.map((item: any) => ({
      id: item.id,
      userId: item.user_id,
      stockId: item.stock_id,
      stockSymbol: item.stock_symbol,
      stockName: item.stock_name,
      createdAt: item.created_at,
    }));
  }

  async checkWatchlist(stockId: number): Promise<boolean> {
    const response = await this.apiClient.instance.get<WatchlistCheckResponse>(
      `/watchlist/check/${stockId}`
    );
    return response.data.in_watchlist || response.data.inWatchlist;
  }

  async getWatchlistCount(): Promise<number> {
    const response = await this.apiClient.instance.get<WatchlistCountResponse>('/watchlist/count');
    return response.data.count;
  }
}

