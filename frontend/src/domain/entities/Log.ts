/**
 * Domain Entity: Log
 * Clean Architecture - Domain Layer
 */
export interface Log {
  timestamp: string;
  message: string;
  labels: {
    service?: string;
    level?: string;
    type?: string;
    alert_name?: string;
    [key: string]: string | undefined;
  };
}

export interface LogStats {
  total_errors: number;
  total_warnings: number;
  total_info: number;
  total_alerts: number;
  time_range_hours: number;
  timestamp: string;
}

export enum LogLevel {
  DEBUG = 'DEBUG',
  INFO = 'INFO',
  WARNING = 'WARNING',
  ERROR = 'ERROR',
}

