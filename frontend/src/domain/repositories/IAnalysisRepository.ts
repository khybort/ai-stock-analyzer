/**
 * Repository Interface: Analysis
 * Clean Architecture - Domain Layer
 */
import { Analysis, AnalysisType } from '../entities/Analysis';

export interface IAnalysisRepository {
  create(data: CreateAnalysisRequest): Promise<Analysis>;
  getById(analysisId: number): Promise<Analysis>;
  getByStockId(stockId: number, limit?: number): Promise<Analysis[]>;
  getByUserId(userId: number, limit?: number): Promise<Analysis[]>;
  update(analysisId: number, data: Partial<Analysis>): Promise<Analysis>;
}

export interface CreateAnalysisRequest {
  stockId?: number;
  symbol?: string;
  analysisType: AnalysisType;
  customPrompt?: string;
  provider?: string;
  modelName?: string;
}

