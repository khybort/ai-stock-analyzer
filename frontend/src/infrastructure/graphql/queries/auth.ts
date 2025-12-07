/**
 * GraphQL Auth Queries
 */
import { gql } from '@apollo/client';

export const ME_QUERY = gql`
  query Me {
    me {
      id
      email
      role
      created_at
      updated_at
    }
  }
`;

