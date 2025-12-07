/**
 * GraphQL Schedule Queries
 */
import { gql } from '@apollo/client';

export const SCHEDULE_QUERY = gql`
  query Schedule($id: Int!) {
    schedule(id: $id) {
      id
      user_id
      stock_id
      analysis_type
      frequency
      status
      next_run_at
      last_run_at
      created_at
      updated_at
    }
  }
`;

export const SCHEDULES_QUERY = gql`
  query Schedules($status: String, $limit: Int, $offset: Int) {
    schedules(status: $status, limit: $limit, offset: $offset) {
      id
      user_id
      stock_id
      analysis_type
      frequency
      status
      next_run_at
      last_run_at
      created_at
      updated_at
    }
  }
`;

