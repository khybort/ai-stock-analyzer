/**
 * Monitoring Repository Implementation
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
import { ApiClient } from '../clients/ApiClient';

export class MonitoringRepository implements IMonitoringRepository {
  constructor(private apiClient: ApiClient) {}

  async getLogs(params: GetLogsParams): Promise<Log[]> {
    const response = await this.apiClient.instance.get<Log[]>('/monitoring/logs', {
      params,
    });
    return response.data;
  }

  async getErrorLogs(params: GetErrorLogsParams): Promise<Log[]> {
    const response = await this.apiClient.instance.get<Log[]>('/monitoring/logs/errors', {
      params,
    });
    return response.data;
  }

  async getAlertLogs(params: GetAlertLogsParams): Promise<Log[]> {
    const response = await this.apiClient.instance.get<Log[]>('/monitoring/logs/alerts', {
      params,
    });
    return response.data;
  }

  async queryLogs(params: QueryLogsParams): Promise<Log[]> {
    const response = await this.apiClient.instance.get<Log[]>('/monitoring/logs/query', {
      params,
    });
    return response.data;
  }

  async getServices(): Promise<string[]> {
    const response = await this.apiClient.instance.get<string[]>('/monitoring/services');
    return response.data;
  }

  async getStats(hours: number): Promise<LogStats> {
    const response = await this.apiClient.instance.get<LogStats>('/monitoring/stats', {
      params: { hours },
    });
    return response.data;
  }
}

