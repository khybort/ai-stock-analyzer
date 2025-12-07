/**
 * GraphQL Stock Queries
 */
import { gql } from '@apollo/client';

export const SEARCH_STOCKS_QUERY = gql`
  query SearchStocks($query: String!, $limit: Int) {
    searchStocks(query: $query, limit: $limit) {
      id
      symbol
      name
      exchange
      sector
      industry
      created_at
    }
  }
`;

export const STOCK_QUERY = gql`
  query Stock($symbol: String!) {
    stock(symbol: $symbol) {
      id
      symbol
      name
      exchange
      sector
      industry
      created_at
    }
  }
`;

export const STOCK_PRICE_QUERY = gql`
  query StockPrice($symbol: String!) {
    stockPrice(symbol: $symbol) {
      stock_id
      price
      volume
      timestamp
      open_price
      high_price
      low_price
      close_price
      change_percent
    }
  }
`;

export const STOCK_HISTORY_QUERY = gql`
  query StockHistory($symbol: String!, $period: String, $interval: String) {
    stockHistory(symbol: $symbol, period: $period, interval: $interval) {
      stock_id
      price
      volume
      timestamp
      open_price
      high_price
      low_price
      close_price
      change_percent
    }
  }
`;

export const STOCK_DETAIL_QUERY = gql`
  query StockDetail($symbol: String!) {
    stockDetail(symbol: $symbol) {
      id
      symbol
      name
      exchange
      sector
      industry
      created_at
      current_price {
        stock_id
        price
        volume
        timestamp
        open_price
        high_price
        low_price
        close_price
        change_percent
      }
      price_history {
        stock_id
        price
        volume
        timestamp
        open_price
        high_price
        low_price
        close_price
        change_percent
      }
    }
  }
`;

