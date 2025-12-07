/**
 * GraphQL Analysis Mutations
 */
import { gql } from '@apollo/client';

export const CREATE_ANALYSIS_MUTATION = gql`
  mutation CreateAnalysis($input: CreateAnalysisInput!) {
    createAnalysis(input: $input) {
      id
      stock_id
      user_id
      analysis_type
      status
      provider
      model_name
      created_at
    }
  }
`;

export const CREATE_ANALYSIS_WITH_PROVIDER_MUTATION = gql`
  mutation CreateAnalysisWithProvider($input: CreateAnalysisWithProviderInput!) {
    createAnalysisWithProvider(input: $input) {
      id
      stock_id
      user_id
      analysis_type
      status
      provider
      model_name
      created_at
    }
  }
`;

