/**
 * GraphQL Dashboard Subscriptions
 */
import { gql } from '@apollo/client';

export const DASHBOARD_UPDATES_SUBSCRIPTION = gql`
  subscription DashboardUpdates {
    dashboardUpdates {
      total_analyses
      active_schedules
      recent_analyses {
        id
        status
        confidence
      }
      top_recommendations {
        id
        recommendation
        confidence
      }
    }
  }
`;

