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
  
  // Handle result field - it can be a dict with 'analysis' key or direct object
  let result = data.result;
  if (result && typeof result === 'object') {
    // If result has 'analysis' key, extract it
    if (result.analysis) {
      // Try to parse as JSON if it's a string
      if (typeof result.analysis === 'string') {
        try {
          const parsed = JSON.parse(result.analysis);
          result = { ...result, parsed };
        } catch {
          // If not JSON, keep as string in a summary field
          result = {
            ...result,
            summary: result.analysis,
            raw: result.analysis,
          };
        }
      }
    }
  }
  
  return {
    id: data.id,
    stockId: data.stock_id,
    userId: data.user_id,
    analysisType: data.analysis_type,
    status: data.status,
    result: result,
    confidence: data.confidence ? parseFloat(String(data.confidence)) : undefined,
    createdAt: data.created_at,
    completedAt: data.completed_at,
  };
}

export class AnalysisRepository implements IAnalysisRepository {
  constructor(private apiClient: ApiClient) {}

  async create(data: CreateAnalysisRequest): Promise<Analysis> {
    // Convert camelCase request to snake_case for backend
    // Support both stock_id and symbol
    const requestBody: any = {
      analysis_type: data.analysisType,
    };
    
    if (data.stockId) {
      requestBody.stock_id = data.stockId;
    }
    if (data.symbol) {
      requestBody.symbol = data.symbol.toUpperCase();
    }
    
    if (data.customPrompt) {
      requestBody.custom_prompt = data.customPrompt;
    }
    if (data.provider) {
      requestBody.provider = data.provider;
    }
    if (data.modelName) {
      requestBody.model_name = data.modelName;
    }
    
    const response = await this.apiClient.instance.post('/analysis', requestBody);
    return transformAnalysis(response.data);
  }

  async getById(analysisId: number): Promise<Analysis> {
    const response = await this.apiClient.instance.get(`/analysis/${analysisId}`);
    return transformAnalysis(response.data);
  }

  async getByStockId(stockId: number, limit: number = 10): Promise<Analysis[]> {
    try {
      const response = await this.apiClient.instance.get('/analysis', {
        params: { stock_id: stockId, limit },
      });
      
      // API returns { analyses: [...], total, page, page_size }
      let analyses = response.data?.analyses;
      
      // Fallback: if analyses is not in response.data, check if response.data is array
      if (!analyses && Array.isArray(response.data)) {
        analyses = response.data;
      }
      
      if (!analyses) {
        console.warn('No analyses found in API response:', response.data);
        return [];
      }
      
      return Array.isArray(analyses) ? analyses.map(transformAnalysis) : [];
    } catch (error: any) {
      console.error('Error fetching analyses:', error);
      throw new Error(error.response?.data?.detail || error.message || 'Failed to fetch analyses');
    }
  }

  async getByUserId(userId: number, limit: number = 10): Promise<Analysis[]> {
    try {
      const response = await this.apiClient.instance.get('/analysis', {
        params: { user_id: userId, limit },
      });
      
      // API returns { analyses: [...], total, page, page_size }
      let analyses = response.data?.analyses;
      
      // Fallback: if analyses is not in response.data, check if response.data is array
      if (!analyses && Array.isArray(response.data)) {
        analyses = response.data;
      }
      
      // Fallback: if still no analyses, try response.data directly
      if (!analyses && response.data) {
        analyses = response.data;
      }
      
      if (!analyses) {
        console.warn('No analyses found in API response:', response.data);
        return [];
      }
      
      return Array.isArray(analyses) ? analyses.map(transformAnalysis) : [];
    } catch (error: any) {
      console.error('Error fetching analyses:', error);
      throw new Error(error.response?.data?.detail || error.message || 'Failed to fetch analyses');
    }
  }

  async update(analysisId: number, data: Partial<Analysis>): Promise<Analysis> {
    const requestBody = toSnakeCase(data as Record<string, any>);
    const response = await this.apiClient.instance.put(`/analysis/${analysisId}`, requestBody);
    return transformAnalysis(response.data);
  }
}

