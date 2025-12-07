/**
 * GraphQL Admin Mutations
 */
import { gql } from '@apollo/client';

export const UPDATE_USER_ROLE_MUTATION = gql`
  mutation UpdateUserRole($user_id: Int!, $input: UpdateUserRoleInput!) {
    updateUserRole(userId: $user_id, input: $input) {
      id
      email
      role
      updated_at
    }
  }
`;

