/**
 * Domain Entity: Schedule
 * Clean Architecture - Domain Layer
 */
export interface Schedule {
  id: number;
  userId: number;
  stockId: number;
  analysisType: string;
  frequency: ScheduleFrequency;
  isActive: boolean;
  nextRunAt?: string;
  lastRunAt?: string;
  createdAt: string;
  updatedAt: string;
}

export enum ScheduleFrequency {
  HOURLY = 'hourly',
  DAILY = 'daily',
  WEEKLY = 'weekly',
  MONTHLY = 'monthly',
}

export enum AnalysisType {
  TECHNICAL = 'technical',
  FUNDAMENTAL = 'fundamental',
  SENTIMENT = 'sentiment',
  COMPREHENSIVE = 'comprehensive',
}

export interface ScheduleConfig {
  time?: string; // HH:mm format
  dayOfWeek?: number; // 0-6 (Sunday-Saturday)
  dayOfMonth?: number; // 1-31
}

