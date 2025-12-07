/**
 * GraphQL Admin Queries
 */
import { gql } from '@apollo/client';

export const USERS_QUERY = gql`
  query Users($limit: Int, $offset: Int) {
    users(limit: $limit, offset: $offset) {
      id
      email
      role
      created_at
      updated_at
    }
  }
`;

