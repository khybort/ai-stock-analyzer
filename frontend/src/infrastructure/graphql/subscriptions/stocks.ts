/**
 * GraphQL Stock Subscriptions
 */
import { gql } from '@apollo/client';

export const STOCK_PRICE_UPDATES_SUBSCRIPTION = gql`
  subscription StockPriceUpdates($symbol: String!) {
    stockPriceUpdates(symbol: $symbol) {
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

