/**
 * Widget Repository Implementation
 * Clean Architecture - Infrastructure Layer
 */
import { IWidgetRepository, CreateWidgetRequest } from '@/domain/repositories/IWidgetRepository';
import { Widget } from '@/domain/entities/Widget';
import { ApiClient } from '../clients/ApiClient';

// Helper to transform snake_case API response to camelCase
function transformWidget(data: any): Widget {
  if (!data) return data;
  return {
    id: data.id,
    userId: data.user_id,
    widgetType: data.widget_type,
    config: data.config,
    position: data.position,
    createdAt: data.created_at,
    updatedAt: data.updated_at,
  };
}

export class WidgetRepository implements IWidgetRepository {
  constructor(private apiClient: ApiClient) {}

  async create(data: CreateWidgetRequest): Promise<Widget> {
    // Convert camelCase request to snake_case for backend
    const requestBody = {
      widget_type: data.widgetType,
      config: data.config,
      position: data.position,
    };
    const response = await this.apiClient.instance.post('/widgets', requestBody);
    return transformWidget(response.data);
  }

  async getById(widgetId: number): Promise<Widget> {
    const response = await this.apiClient.instance.get(`/widgets/${widgetId}`);
    return transformWidget(response.data);
  }

  async getByUserId(userId: number): Promise<Widget[]> {
    const response = await this.apiClient.instance.get('/widgets', {
      params: { user_id: userId },
    });
    return (response.data || []).map(transformWidget);
  }

  async update(widgetId: number, data: Partial<Widget>): Promise<Widget> {
    // Convert camelCase to snake_case
    const requestBody: Record<string, any> = {};
    if (data.widgetType !== undefined) requestBody.widget_type = data.widgetType;
    if (data.config !== undefined) requestBody.config = data.config;
    if (data.position !== undefined) requestBody.position = data.position;
    
    const response = await this.apiClient.instance.put(`/widgets/${widgetId}`, requestBody);
    return transformWidget(response.data);
  }

  async delete(widgetId: number): Promise<void> {
    await this.apiClient.instance.delete(`/widgets/${widgetId}`);
  }
}

