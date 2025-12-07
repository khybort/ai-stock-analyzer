/**
 * Analysis Repository Implementation
 * Clean Architecture - Infrastructure Layer
 */
import { IAnalysisRepository, CreateAnalysisRequest } from '@/domain/repositories/IAnalysisRepository';
import { Analysis } from '@/domain/entities/Analysis';
import { ApiClient } from '../clients/ApiClient';

export class AnalysisRepository implements IAnalysisRepository {
  constructor(private apiClient: ApiClient) {}

  async create(data: CreateAnalysisRequest): Promise<Analysis> {
    const response = await this.apiClient.instance.post('/analysis', data);
    return response.data;
  }

  async getById(analysisId: number): Promise<Analysis> {
    const response = await this.apiClient.instance.get(`/analysis/${analysisId}`);
    return response.data;
  }

  async getByStockId(stockId: number, limit: number = 10): Promise<Analysis[]> {
    const response = await this.apiClient.instance.get('/analysis', {
      params: { stock_id: stockId, limit },
    });
    return response.data;
  }

  async getByUserId(userId: number, limit: number = 10): Promise<Analysis[]> {
    const response = await this.apiClient.instance.get('/analysis', {
      params: { user_id: userId, limit },
    });
    return response.data;
  }

  async update(analysisId: number, data: Partial<Analysis>): Promise<Analysis> {
    const response = await this.apiClient.instance.put(`/analysis/${analysisId}`, data);
    return response.data;
  }
}

