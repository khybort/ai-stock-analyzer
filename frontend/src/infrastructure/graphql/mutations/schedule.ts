/**
 * GraphQL Schedule Mutations
 */
import { gql } from '@apollo/client';

export const CREATE_SCHEDULE_MUTATION = gql`
  mutation CreateSchedule($input: CreateScheduleInput!) {
    createSchedule(input: $input) {
      id
      user_id
      stock_id
      analysis_type
      frequency
      status
      next_run_at
      created_at
    }
  }
`;

export const UPDATE_SCHEDULE_MUTATION = gql`
  mutation UpdateSchedule($id: Int!, $input: UpdateScheduleInput!) {
    updateSchedule(id: $id, input: $input) {
      id
      user_id
      stock_id
      analysis_type
      frequency
      status
      next_run_at
      last_run_at
      updated_at
    }
  }
`;

export const DELETE_SCHEDULE_MUTATION = gql`
  mutation DeleteSchedule($id: Int!) {
    deleteSchedule(id: $id)
  }
`;

export const TOGGLE_SCHEDULE_MUTATION = gql`
  mutation ToggleSchedule($id: Int!) {
    toggleSchedule(id: $id) {
      id
      status
      updated_at
    }
  }
`;

