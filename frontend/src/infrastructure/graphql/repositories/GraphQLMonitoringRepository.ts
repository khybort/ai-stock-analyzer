/**
 * GraphQL Monitoring Repository Implementation
 * Clean Architecture - Infrastructure Layer
 */
import {
  IMonitoringRepository,
  GetLogsParams,
  GetErrorLogsParams,
  GetAlertLogsParams,
  QueryLogsParams,
} from '@/domain/repositories/IMonitoringRepository';
import { Log, LogStats } from '@/domain/entities/Log';
import { ApolloClient } from '@apollo/client';
import {
  LOGS_QUERY,
  ERROR_LOGS_QUERY,
  ALERT_LOGS_QUERY,
  LOG_STATS_QUERY,
  SERVICES_QUERY,
} from '../queries/monitoring';

export class GraphQLMonitoringRepository implements IMonitoringRepository {
  constructor(private apolloClient: ApolloClient<any>) {}

  async getLogs(params: GetLogsParams): Promise<Log[]> {
    const { data } = await this.apolloClient.query({
      query: LOGS_QUERY,
      variables: {
        service: params.service,
        level: params.level,
        limit: params.limit || 100,
        hours: params.hours || 1,
      },
      fetchPolicy: 'network-only',
    });

    return (data.logs || []).map(this.mapToLog);
  }

  async getErrorLogs(params: GetErrorLogsParams): Promise<Log[]> {
    const { data } = await this.apolloClient.query({
      query: ERROR_LOGS_QUERY,
      variables: {
        service: params.service,
        limit: params.limit || 100,
        hours: params.hours || 24,
      },
      fetchPolicy: 'network-only',
    });

    return (data.errorLogs || []).map(this.mapToLog);
  }

  async getAlertLogs(params: GetAlertLogsParams): Promise<Log[]> {
    const { data } = await this.apolloClient.query({
      query: ALERT_LOGS_QUERY,
      variables: {
        alertName: params.alert_name,
        service: params.service,
        limit: params.limit || 100,
        hours: params.hours || 24,
      },
      fetchPolicy: 'network-only',
    });

    return (data.alertLogs || []).map(this.mapToLog);
  }

  async queryLogs(params: QueryLogsParams): Promise<Log[]> {
    // For custom queries, we might need a different GraphQL query
    // For now, we'll use the general logs query with filters
    const { data } = await this.apolloClient.query({
      query: LOGS_QUERY,
      variables: {
        limit: params.limit || 100,
        // Note: Custom query string is not directly supported in this simplified implementation
        // A more advanced implementation would require a custom GraphQL query
      },
      fetchPolicy: 'network-only',
    });

    // Filter results based on query string (client-side filtering)
    const logs = (data.logs || []).map(this.mapToLog);
    if (params.query) {
      return logs.filter((log) =>
        log.message.toLowerCase().includes(params.query.toLowerCase())
      );
    }
    return logs;
  }

  async getServices(): Promise<string[]> {
    const { data } = await this.apolloClient.query({
      query: SERVICES_QUERY,
      fetchPolicy: 'network-only',
    });

    return data.services || [];
  }

  async getStats(hours: number): Promise<LogStats> {
    const { data } = await this.apolloClient.query({
      query: LOG_STATS_QUERY,
      variables: {
        hours,
      },
      fetchPolicy: 'network-only',
    });

    const stats = data.logStats;
    return {
      total_errors: stats.error || 0,
      total_warnings: stats.warning || 0,
      total_info: stats.info || 0,
      total_alerts: stats.alerts || 0,
      time_range_hours: hours,
      timestamp: new Date().toISOString(),
    };
  }

  private mapToLog(gqlLog: any): Log {
    return {
      timestamp: gqlLog.timestamp,
      message: typeof gqlLog.message === 'string' ? gqlLog.message : JSON.stringify(gqlLog.message),
      labels: typeof gqlLog.labels === 'object' ? gqlLog.labels : {},
    };
  }
}

