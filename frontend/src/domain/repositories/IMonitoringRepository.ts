/**
 * Repository Interface: Monitoring
 * Clean Architecture - Domain Layer
 */
import { Log, LogStats } from '../entities/Log';

export interface IMonitoringRepository {
  getLogs(params: GetLogsParams): Promise<Log[]>;
  getErrorLogs(params: GetErrorLogsParams): Promise<Log[]>;
  getAlertLogs(params: GetAlertLogsParams): Promise<Log[]>;
  queryLogs(params: QueryLogsParams): Promise<Log[]>;
  getServices(): Promise<string[]>;
  getStats(hours: number): Promise<LogStats>;
}

export interface GetLogsParams {
  service?: string;
  level?: string;
  limit?: number;
  hours?: number;
}

export interface GetErrorLogsParams {
  service?: string;
  limit?: number;
  hours?: number;
}

export interface GetAlertLogsParams {
  alert_name?: string;
  limit?: number;
  hours?: number;
}

export interface QueryLogsParams {
  query: string;
  limit?: number;
  start_time?: string;
  end_time?: string;
}

