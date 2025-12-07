/**
 * Schedule Repository Implementation
 * Clean Architecture - Infrastructure Layer
 */
import { IScheduleRepository, CreateScheduleRequest } from '@/domain/repositories/IScheduleRepository';
import { Schedule } from '@/domain/entities/Schedule';
import { ApiClient } from '../clients/ApiClient';

export class ScheduleRepository implements IScheduleRepository {
  constructor(private apiClient: ApiClient) {}

  async create(data: CreateScheduleRequest): Promise<Schedule> {
    const response = await this.apiClient.instance.post('/schedules', data);
    return response.data;
  }

  async getById(scheduleId: number): Promise<Schedule> {
    const response = await this.apiClient.instance.get(`/schedules/${scheduleId}`);
    return response.data;
  }

  async getByUserId(userId: number): Promise<Schedule[]> {
    const response = await this.apiClient.instance.get('/schedules', {
      params: { user_id: userId },
    });
    return response.data;
  }

  async update(scheduleId: number, data: Partial<Schedule>): Promise<Schedule> {
    const response = await this.apiClient.instance.put(`/schedules/${scheduleId}`, data);
    return response.data;
  }

  async delete(scheduleId: number): Promise<void> {
    await this.apiClient.instance.delete(`/schedules/${scheduleId}`);
  }
}

