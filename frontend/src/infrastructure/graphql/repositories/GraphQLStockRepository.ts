/**
 * GraphQL Stock Repository Implementation
 * Clean Architecture - Infrastructure Layer
 * 
 * This repository uses GraphQL client to fetch data, but still returns domain entities.
 * GraphQL is only used here in the infrastructure layer for data fetching.
 */
import { IStockRepository } from '@/domain/repositories/IStockRepository';
import { Stock, StockDetail, StockPrice } from '@/domain/entities/Stock';
import { ApolloClient } from '@apollo/client';
import {
  SEARCH_STOCKS_QUERY,
  STOCK_QUERY,
  STOCK_PRICE_QUERY,
  STOCK_HISTORY_QUERY,
  STOCK_DETAIL_QUERY,
} from '../queries/stocks';

export class GraphQLStockRepository implements IStockRepository {
  constructor(private apolloClient: ApolloClient<any>) {}

  async search(query: string, limit: number = 10): Promise<Stock[]> {
    const { data } = await this.apolloClient.query({
      query: SEARCH_STOCKS_QUERY,
      variables: { query, limit },
    });

    // Map GraphQL response to domain entities
    return data.searchStocks.map((gqlStock: any) => ({
      id: gqlStock.id,
      symbol: gqlStock.symbol,
      name: gqlStock.name,
      exchange: gqlStock.exchange,
      sector: gqlStock.sector,
      industry: gqlStock.industry,
      createdAt: new Date(gqlStock.createdAt),
    }));
  }

  async getBySymbol(symbol: string): Promise<Stock> {
    const { data } = await this.apolloClient.query({
      query: STOCK_QUERY,
      variables: { symbol },
    });

    if (!data.stock) {
      throw new Error(`Stock with symbol ${symbol} not found`);
    }

    const gqlStock = data.stock;
    return {
      id: gqlStock.id,
      symbol: gqlStock.symbol,
      name: gqlStock.name,
      exchange: gqlStock.exchange,
      sector: gqlStock.sector,
      industry: gqlStock.industry,
      createdAt: new Date(gqlStock.created_at),
    };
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
    const { data } = await this.apolloClient.query({
      query: STOCK_DETAIL_QUERY,
      variables: { symbol },
    });

    if (!data.stockDetail) {
      throw new Error(`Stock detail for ${symbol} not found`);
    }

    const gqlDetail = data.stockDetail;
    const stock: Stock = {
      id: gqlDetail.id,
      symbol: gqlDetail.symbol,
      name: gqlDetail.name,
      exchange: gqlDetail.exchange,
      sector: gqlDetail.sector,
      industry: gqlDetail.industry,
      createdAt: new Date(gqlDetail.created_at),
    };

    const currentPrice: StockPrice | null = gqlDetail.current_price
      ? {
          stockId: gqlDetail.current_price.stock_id,
          price: parseFloat(gqlDetail.current_price.price),
          volume: gqlDetail.current_price.volume,
          timestamp: new Date(gqlDetail.current_price.timestamp),
          openPrice: gqlDetail.current_price.open_price
            ? parseFloat(gqlDetail.current_price.open_price)
            : undefined,
          highPrice: gqlDetail.current_price.high_price
            ? parseFloat(gqlDetail.current_price.high_price)
            : undefined,
          lowPrice: gqlDetail.current_price.low_price
            ? parseFloat(gqlDetail.current_price.low_price)
            : undefined,
          closePrice: gqlDetail.current_price.close_price
            ? parseFloat(gqlDetail.current_price.close_price)
            : undefined,
        }
      : null;

    const priceHistory: StockPrice[] = (gqlDetail.price_history || []).map((ph: any) => ({
      stockId: ph.stock_id,
      price: parseFloat(ph.price),
      volume: ph.volume,
      timestamp: new Date(ph.timestamp),
      openPrice: ph.open_price ? parseFloat(ph.open_price) : undefined,
      highPrice: ph.high_price ? parseFloat(ph.high_price) : undefined,
      lowPrice: ph.low_price ? parseFloat(ph.low_price) : undefined,
      closePrice: ph.close_price ? parseFloat(ph.close_price) : undefined,
    }));

    return {
      stock,
      currentPrice,
      priceHistory: options?.includeHistory !== false ? priceHistory : [],
      // Analysis and recommendation would come from separate queries if needed
      analysis: undefined,
      recommendation: undefined,
    };
  }

  async getPrice(symbol: string): Promise<StockPrice> {
    const { data } = await this.apolloClient.query({
      query: STOCK_PRICE_QUERY,
      variables: { symbol },
    });

    if (!data.stockPrice) {
      throw new Error(`Stock price for ${symbol} not found`);
    }

    const gqlPrice = data.stockPrice;
    return {
      stockId: gqlPrice.stock_id,
      price: parseFloat(gqlPrice.price),
      volume: gqlPrice.volume,
      timestamp: new Date(gqlPrice.timestamp),
      openPrice: gqlPrice.open_price ? parseFloat(gqlPrice.open_price) : undefined,
      highPrice: gqlPrice.high_price ? parseFloat(gqlPrice.high_price) : undefined,
      lowPrice: gqlPrice.low_price ? parseFloat(gqlPrice.low_price) : undefined,
      closePrice: gqlPrice.close_price ? parseFloat(gqlPrice.close_price) : undefined,
    };
  }

  async getHistory(symbol: string, from: string, to: string): Promise<StockPrice[]> {
    // Convert date range to period/interval for GraphQL
    const period = this.calculatePeriod(from, to);
    const interval = this.calculateInterval(from, to);

    const { data } = await this.apolloClient.query({
      query: STOCK_HISTORY_QUERY,
      variables: { symbol, period, interval },
    });

    return (data.stockHistory || []).map((ph: any) => ({
      stockId: ph.stock_id,
      price: parseFloat(ph.price),
      volume: ph.volume,
      timestamp: new Date(ph.timestamp),
      openPrice: ph.open_price ? parseFloat(ph.open_price) : undefined,
      highPrice: ph.high_price ? parseFloat(ph.high_price) : undefined,
      lowPrice: ph.low_price ? parseFloat(ph.low_price) : undefined,
      closePrice: ph.close_price ? parseFloat(ph.close_price) : undefined,
    }));
  }

  private calculatePeriod(from: string, to: string): string {
    const fromDate = new Date(from);
    const toDate = new Date(to);
    const daysDiff = Math.ceil((toDate.getTime() - fromDate.getTime()) / (1000 * 60 * 60 * 24));

    if (daysDiff <= 5) return '5d';
    if (daysDiff <= 30) return '1mo';
    if (daysDiff <= 90) return '3mo';
    if (daysDiff <= 180) return '6mo';
    if (daysDiff <= 365) return '1y';
    return '2y';
  }

  private calculateInterval(from: string, to: string): string {
    const fromDate = new Date(from);
    const toDate = new Date(to);
    const daysDiff = Math.ceil((toDate.getTime() - fromDate.getTime()) / (1000 * 60 * 60 * 24));

    if (daysDiff <= 5) return '1h';
    if (daysDiff <= 30) return '1d';
    if (daysDiff <= 90) return '1d';
    return '1wk';
  }
}

