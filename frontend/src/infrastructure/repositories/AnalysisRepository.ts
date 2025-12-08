/**
 * Analysis Repository Implementation
 * Clean Architecture - Infrastructure Layer
 */
import { IAnalysisRepository, CreateAnalysisRequest } from '@/domain/repositories/IAnalysisRepository';
import { Analysis } from '@/domain/entities/Analysis';
import { ApiClient } from '../clients/ApiClient';

// Helper to transform camelCase to snake_case for API requests
function toSnakeCase(data: Record<string, any>): Record<string, any> {
  const result: Record<string, any> = {};
  for (const key in data) {
    if (data[key] !== undefined) {
      // Convert camelCase to snake_case
      const snakeKey = key.replace(/([A-Z])/g, '_$1').toLowerCase();
      result[snakeKey] = data[key];
    }
  }
  return result;
}

// Helper to transform snake_case API response to camelCase
function transformAnalysis(data: any): Analysis {
  if (!data) return data;
  return {
    id: data.id,
    stockId: data.stock_id,
    userId: data.user_id,
    analysisType: data.analysis_type,
    status: data.status,
    result: data.result,
    confidence: data.confidence ? parseFloat(data.confidence) : undefined,
    createdAt: data.created_at,
    completedAt: data.completed_at,
  };
}

export class AnalysisRepository implements IAnalysisRepository {
  constructor(private apiClient: ApiClient) {}

  async create(data: CreateAnalysisRequest): Promise<Analysis> {
    // Convert camelCase request to snake_case for backend
    const requestBody = {
      stock_id: data.stockId,
      analysis_type: data.analysisType,
      custom_prompt: data.customPrompt,
      provider: data.provider,
      model_name: data.modelName,
    };
    const response = await this.apiClient.instance.post('/analysis', requestBody);
    return transformAnalysis(response.data);
  }

  async getById(analysisId: number): Promise<Analysis> {
    const response = await this.apiClient.instance.get(`/analysis/${analysisId}`);
    return transformAnalysis(response.data);
  }

  async getByStockId(stockId: number, limit: number = 10): Promise<Analysis[]> {
    const response = await this.apiClient.instance.get('/analysis', {
      params: { stock_id: stockId, limit },
    });
    return (response.data || []).map(transformAnalysis);
  }

  async getByUserId(userId: number, limit: number = 10): Promise<Analysis[]> {
    const response = await this.apiClient.instance.get('/analysis', {
      params: { user_id: userId, limit },
    });
    return (response.data || []).map(transformAnalysis);
  }

  async update(analysisId: number, data: Partial<Analysis>): Promise<Analysis> {
    const requestBody = toSnakeCase(data as Record<string, any>);
    const response = await this.apiClient.instance.put(`/analysis/${analysisId}`, requestBody);
    return transformAnalysis(response.data);
  }
}

