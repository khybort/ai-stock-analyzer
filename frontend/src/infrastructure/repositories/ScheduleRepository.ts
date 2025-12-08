/**
 * Schedule Repository Implementation
 * Clean Architecture - Infrastructure Layer
 */
import { IScheduleRepository, CreateScheduleRequest } from '@/domain/repositories/IScheduleRepository';
import { Schedule } from '@/domain/entities/Schedule';
import { ApiClient } from '../clients/ApiClient';

// Helper to transform snake_case API response to camelCase
function transformSchedule(data: any): Schedule {
  if (!data) return data;
  return {
    id: data.id,
    userId: data.user_id,
    stockId: data.stock_id,
    analysisType: data.analysis_type,
    frequency: data.frequency,
    isActive: data.is_active,
    config: data.config,
    lastRun: data.last_run,
    nextRun: data.next_run,
    createdAt: data.created_at,
    updatedAt: data.updated_at,
  };
}

export class ScheduleRepository implements IScheduleRepository {
  constructor(private apiClient: ApiClient) {}

  async create(data: CreateScheduleRequest): Promise<Schedule> {
    // Convert camelCase request to snake_case for backend
    const requestBody = {
      stock_id: data.stockId,
      analysis_type: data.analysisType,
      frequency: data.frequency,
      is_active: data.isActive,
      config: data.config,
    };
    const response = await this.apiClient.instance.post('/schedules', requestBody);
    return transformSchedule(response.data);
  }

  async getById(scheduleId: number): Promise<Schedule> {
    const response = await this.apiClient.instance.get(`/schedules/${scheduleId}`);
    return transformSchedule(response.data);
  }

  async getByUserId(userId: number): Promise<Schedule[]> {
    const response = await this.apiClient.instance.get('/schedules', {
      params: { user_id: userId },
    });
    return (response.data || []).map(transformSchedule);
  }

  async update(scheduleId: number, data: Partial<Schedule>): Promise<Schedule> {
    // Convert camelCase to snake_case
    const requestBody: Record<string, any> = {};
    if (data.stockId !== undefined) requestBody.stock_id = data.stockId;
    if (data.analysisType !== undefined) requestBody.analysis_type = data.analysisType;
    if (data.frequency !== undefined) requestBody.frequency = data.frequency;
    if (data.isActive !== undefined) requestBody.is_active = data.isActive;
    if (data.config !== undefined) requestBody.config = data.config;
    
    const response = await this.apiClient.instance.put(`/schedules/${scheduleId}`, requestBody);
    return transformSchedule(response.data);
  }

  async delete(scheduleId: number): Promise<void> {
    await this.apiClient.instance.delete(`/schedules/${scheduleId}`);
  }
}

