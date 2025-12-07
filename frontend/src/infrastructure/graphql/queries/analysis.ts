/**
 * GraphQL Analysis Queries
 */
import { gql } from '@apollo/client';

export const ANALYSIS_QUERY = gql`
  query Analysis($id: Int!) {
    analysis(id: $id) {
      id
      stock_id
      user_id
      analysis_type
      prompt
      result
      confidence
      status
      provider
      model_name
      created_at
      completed_at
    }
  }
`;

export const ANALYSES_QUERY = gql`
  query Analyses($stock_id: Int, $limit: Int, $offset: Int) {
    analyses(stock_id: $stock_id, limit: $limit, offset: $offset) {
      id
      stock_id
      user_id
      analysis_type
      prompt
      result
      confidence
      status
      provider
      model_name
      created_at
      completed_at
    }
  }
`;

