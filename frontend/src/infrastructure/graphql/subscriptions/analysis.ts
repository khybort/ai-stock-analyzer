/**
 * GraphQL Analysis Subscriptions
 */
import { gql } from '@apollo/client';

export const ANALYSIS_UPDATES_SUBSCRIPTION = gql`
  subscription AnalysisUpdates($analysisId: Int!) {
    analysisUpdates(analysisId: $analysisId) {
      id
      status
      confidence
      result
      completedAt
    }
  }
`;

