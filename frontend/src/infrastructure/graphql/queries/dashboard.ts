/**
 * GraphQL Dashboard Queries
 */
import { gql } from '@apollo/client';

export const DASHBOARD_SUMMARY_QUERY = gql`
  query DashboardSummary {
    dashboardSummary {
      total_analyses
      active_schedules
      total_widgets
      recent_analyses {
        id
        stock_id
        analysis_type
        status
        confidence
        created_at
      }
      top_recommendations {
        id
        stock_id
        recommendation
        confidence
        reasoning
      }
    }
  }
`;

export const REALTIME_DASHBOARD_QUERY = gql`
  query RealtimeDashboard {
    realtimeDashboard {
      total_analyses
      active_schedules
      total_widgets
      recent_analyses {
        id
        stock_id
        analysis_type
        status
        confidence
        created_at
      }
      top_recommendations {
        id
        stock_id
        recommendation
        confidence
        reasoning
      }
    }
  }
`;

