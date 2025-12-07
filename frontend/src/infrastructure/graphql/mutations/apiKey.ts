/**
 * GraphQL API Key Mutations
 */
import { gql } from '@apollo/client';

export const CREATE_API_KEY_MUTATION = gql`
  mutation CreateApiKey($input: CreateAPIKeyInput!) {
    createApiKey(input: $input) {
      id
      user_id
      provider
      model_name
      is_active
      created_at
    }
  }
`;

export const UPDATE_API_KEY_MUTATION = gql`
  mutation UpdateApiKey($id: Int!, $input: UpdateAPIKeyInput!) {
    updateApiKey(id: $id, input: $input) {
      id
      user_id
      provider
      model_name
      is_active
      updated_at
    }
  }
`;

export const DELETE_API_KEY_MUTATION = gql`
  mutation DeleteApiKey($id: Int!) {
    deleteApiKey(id: $id)
  }
`;

