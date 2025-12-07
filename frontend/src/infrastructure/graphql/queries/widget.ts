/**
 * GraphQL Widget Queries
 */
import { gql } from '@apollo/client';

export const WIDGET_QUERY = gql`
  query Widget($id: Int!) {
    widget(id: $id) {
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
      updated_at
    }
  }
`;

export const WIDGETS_QUERY = gql`
  query Widgets($widget_type: String, $limit: Int, $offset: Int) {
    widgets(widget_type: $widget_type, limit: $limit, offset: $offset) {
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
      updated_at
    }
  }
`;

