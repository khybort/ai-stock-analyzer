/**
 * Widget Repository Implementation
 * Clean Architecture - Infrastructure Layer
 */
import { IWidgetRepository, CreateWidgetRequest } from '@/domain/repositories/IWidgetRepository';
import { Widget } from '@/domain/entities/Widget';
import { ApiClient } from '../clients/ApiClient';

export class WidgetRepository implements IWidgetRepository {
  constructor(private apiClient: ApiClient) {}

  async create(data: CreateWidgetRequest): Promise<Widget> {
    const response = await this.apiClient.instance.post('/widgets', data);
    return response.data;
  }

  async getById(widgetId: number): Promise<Widget> {
    const response = await this.apiClient.instance.get(`/widgets/${widgetId}`);
    return response.data;
  }

  async getByUserId(userId: number): Promise<Widget[]> {
    const response = await this.apiClient.instance.get('/widgets', {
      params: { user_id: userId },
    });
    return response.data;
  }

  async update(widgetId: number, data: Partial<Widget>): Promise<Widget> {
    const response = await this.apiClient.instance.put(`/widgets/${widgetId}`, data);
    return response.data;
  }

  async delete(widgetId: number): Promise<void> {
    await this.apiClient.instance.delete(`/widgets/${widgetId}`);
  }
}

