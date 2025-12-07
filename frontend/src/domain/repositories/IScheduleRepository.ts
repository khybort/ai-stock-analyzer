/**
 * Repository Interface: Schedule
 * Clean Architecture - Domain Layer
 */
import { Schedule, ScheduleFrequency } from '../entities/Schedule';

export interface IScheduleRepository {
  create(data: CreateScheduleRequest): Promise<Schedule>;
  getById(scheduleId: number): Promise<Schedule>;
  getByUserId(userId: number): Promise<Schedule[]>;
  update(scheduleId: number, data: Partial<Schedule>): Promise<Schedule>;
  delete(scheduleId: number): Promise<void>;
}

export interface CreateScheduleRequest {
  stockId: number;
  analysisType: string;
  frequency: ScheduleFrequency;
  isActive: boolean;
  config?: ScheduleConfig;
}

export interface ScheduleConfig {
  time?: string;
  dayOfWeek?: number;
  dayOfMonth?: number;
}

