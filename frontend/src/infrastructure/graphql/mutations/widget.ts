/**
 * GraphQL Widget Mutations
 */
import { gql } from '@apollo/client';

export const CREATE_WIDGET_MUTATION = gql`
  mutation CreateWidget($input: CreateWidgetInput!) {
    createWidget(input: $input) {
      id
      user_id
      widget_type
      title
      config
      position_x
      position_y
      width
      height
      created_at
    }
  }
`;

export const UPDATE_WIDGET_MUTATION = gql`
  mutation UpdateWidget($id: Int!, $input: UpdateWidgetInput!) {
    updateWidget(id: $id, input: $input) {
      id
      user_id
      widget_type
      title
      config
      position_x
      position_y
      width
      height
      updated_at
    }
  }
`;

export const DELETE_WIDGET_MUTATION = gql`
  mutation DeleteWidget($id: Int!) {
    deleteWidget(id: $id)
  }
`;

