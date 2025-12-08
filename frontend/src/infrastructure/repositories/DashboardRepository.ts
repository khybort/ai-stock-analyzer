/**
 * Dashboard Repository Implementation
 * Clean Architecture - Infrastructure Layer
 */
import { ApiClient } from '../clients/ApiClient';

// CamelCase interfaces for frontend use
export interface DashboardSummary {
  totalWatchedStocks: number;
  totalAnalyses: number;
  pendingAnalyses: number;
  activeSchedules: number;
  latestRecommendations: Array<{
    id: number;
    stockId: number;
    recommendationType: string;
    score: number;
    reasoning: string;
    confidence: number;
    createdAt: string;
  }>;
}

export interface DashboardStats {
  totalStocks: number;
  totalAnalyses: number;
  analysesToday: number;
  averageConfidence: number | null;
  topPerformingStocks: Array<{
    stockId: number;
    score: number;
    recommendation: string;
  }>;
  recentActivity: Array<{
    type: string;
    id: number;
    stockId: number;
    status: string;
    createdAt: string;
  }>;
}

// Transform snake_case API response to camelCase
function transformSummary(data: any): DashboardSummary {
  return {
    totalWatchedStocks: data.total_watched_stocks,
    totalAnalyses: data.total_analyses,
    pendingAnalyses: data.pending_analyses,
    activeSchedules: data.active_schedules,
    latestRecommendations: (data.latest_recommendations || []).map((r: any) => ({
      id: r.id,
      stockId: r.stock_id,
      recommendationType: r.recommendation_type,
      score: r.score,
      reasoning: r.reasoning,
      confidence: r.confidence,
      createdAt: r.created_at,
    })),
  };
}

function transformStats(data: any): DashboardStats {
  return {
    totalStocks: data.total_stocks,
    totalAnalyses: data.total_analyses,
    analysesToday: data.analyses_today,
    averageConfidence: data.average_confidence,
    topPerformingStocks: (data.top_performing_stocks || []).map((s: any) => ({
      stockId: s.stock_id,
      score: s.score,
      recommendation: s.recommendation,
    })),
    recentActivity: (data.recent_activity || []).map((a: any) => ({
      type: a.type,
      id: a.id,
      stockId: a.stock_id,
      status: a.status,
      createdAt: a.created_at,
    })),
  };
}

export class DashboardRepository {
  constructor(private apiClient: ApiClient) {}

  async getSummary(): Promise<DashboardSummary> {
    const response = await this.apiClient.instance.get('/dashboard/summary');
    return transformSummary(response.data);
  }

  async getStats(): Promise<DashboardStats> {
    const response = await this.apiClient.instance.get('/dashboard/stats');
    return transformStats(response.data);
  }
}

