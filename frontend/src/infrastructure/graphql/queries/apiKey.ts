/**
 * GraphQL API Key Queries
 */
import { gql } from '@apollo/client';

export const API_KEYS_QUERY = gql`
  query ApiKeys {
    apiKeys {
      id
      user_id
      provider
      model_name
      is_active
      created_at
      updated_at
    }
  }
`;

