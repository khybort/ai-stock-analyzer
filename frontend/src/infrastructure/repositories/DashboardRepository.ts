/**
 * Dashboard Repository Implementation
 * Clean Architecture - Infrastructure Layer
 */
import { ApiClient } from '../clients/ApiClient';

export interface DashboardSummary {
  total_watched_stocks: number;
  total_analyses: number;
  pending_analyses: number;
  active_schedules: number;
  latest_recommendations: Array<{
    id: number;
    stock_id: number;
    recommendation_type: string;
    score: number;
    reasoning: string;
    confidence: number;
    created_at: string;
  }>;
}

export interface DashboardStats {
  total_stocks: number;
  total_analyses: number;
  analyses_today: number;
  average_confidence: number | null;
  top_performing_stocks: Array<{
    stock_id: number;
    score: number;
    recommendation: string;
  }>;
  recent_activity: Array<{
    type: string;
    id: number;
    stock_id: number;
    status: string;
    created_at: string;
  }>;
}

export class DashboardRepository {
  constructor(private apiClient: ApiClient) {}

  async getSummary(): Promise<DashboardSummary> {
    const response = await this.apiClient.instance.get('/api/v1/dashboard/summary');
    return response.data;
  }

  async getStats(): Promise<DashboardStats> {
    const response = await this.apiClient.instance.get('/api/v1/dashboard/stats');
    return response.data;
  }
}

