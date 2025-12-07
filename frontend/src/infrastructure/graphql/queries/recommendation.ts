/**
 * GraphQL Recommendation Queries
 */
import { gql } from '@apollo/client';

export const RECOMMENDATIONS_QUERY = gql`
  query Recommendations($stock_id: Int, $min_score: Float, $limit: Int) {
    recommendations(stock_id: $stock_id, min_score: $min_score, limit: $limit) {
      id
      stock_id
      user_id
      recommendation
      confidence
      reasoning
      created_at
    }
  }
`;

