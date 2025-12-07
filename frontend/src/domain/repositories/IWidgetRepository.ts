/**
 * Repository Interface: Widget
 * Clean Architecture - Domain Layer
 */
import { Widget } from '../entities/Widget';

export interface IWidgetRepository {
  create(data: CreateWidgetRequest): Promise<Widget>;
  getById(widgetId: number): Promise<Widget>;
  getByUserId(userId: number): Promise<Widget[]>;
  update(widgetId: number, data: Partial<Widget>): Promise<Widget>;
  delete(widgetId: number): Promise<void>;
}

export interface CreateWidgetRequest {
  widgetType: string;
  config: Record<string, any>;
  position?: {
    x: number;
    y: number;
    width: number;
    height: number;
  };
}

