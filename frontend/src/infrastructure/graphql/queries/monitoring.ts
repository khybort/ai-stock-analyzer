/**
 * GraphQL Monitoring Queries
 */
import { gql } from '@apollo/client';

export const LOGS_QUERY = gql`
  query Logs($service: String, $level: String, $limit: Int, $hours: Int) {
    logs(service: $service, level: $level, limit: $limit, hours: $hours) {
      timestamp
      labels
      message
    }
  }
`;

export const ERROR_LOGS_QUERY = gql`
  query ErrorLogs($service: String, $limit: Int, $hours: Int) {
    errorLogs(service: $service, limit: $limit, hours: $hours) {
      timestamp
      labels
      message
    }
  }
`;

export const ALERT_LOGS_QUERY = gql`
  query AlertLogs($alertName: String, $service: String, $limit: Int, $hours: Int) {
    alertLogs(alertName: $alertName, service: $service, limit: $limit, hours: $hours) {
      timestamp
      labels
      message
    }
  }
`;

export const LOG_STATS_QUERY = gql`
  query LogStats($service: String, $hours: Int) {
    logStats(service: $service, hours: $hours) {
      total
      info
      warning
      error
      debug
      alerts
    }
  }
`;

export const SERVICES_QUERY = gql`
  query Services {
    services
  }
`;

