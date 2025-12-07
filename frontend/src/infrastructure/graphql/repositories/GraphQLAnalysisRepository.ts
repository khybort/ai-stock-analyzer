/**
 * GraphQL Analysis Repository Implementation
 * Clean Architecture - Infrastructure Layer
 */
import { IAnalysisRepository, CreateAnalysisRequest } from '@/domain/repositories/IAnalysisRepository';
import { Analysis } from '@/domain/entities/Analysis';
import { ApolloClient } from '@apollo/client';
import {
  ANALYSIS_QUERY,
  ANALYSES_QUERY,
  CREATE_ANALYSIS_MUTATION,
  CREATE_ANALYSIS_WITH_PROVIDER_MUTATION,
} from '../queries/analysis';
// Types are handled in the mapping function

export class GraphQLAnalysisRepository implements IAnalysisRepository {
  constructor(private apolloClient: ApolloClient<any>) {}

  async create(data: CreateAnalysisRequest): Promise<Analysis> {
    // Use the appropriate mutation based on whether provider is specified
    const mutation = data.provider
      ? CREATE_ANALYSIS_WITH_PROVIDER_MUTATION
      : CREATE_ANALYSIS_MUTATION;

    const input = data.provider
      ? {
          stock_id: data.stockId,
          analysis_type: data.analysisType.toLowerCase(),
          provider: data.provider,
          model_name: data.modelName,
          prompt: data.customPrompt,
        }
      : {
          stock_id: data.stockId,
          analysis_type: data.analysisType.toLowerCase(),
          prompt: data.customPrompt,
        };

    const { data: result } = await this.apolloClient.mutate({
      mutation,
      variables: { input },
    });

    const gqlAnalysis = data.provider
      ? result.createAnalysisWithProvider
      : result.createAnalysis;
    return this.mapToEntity(gqlAnalysis);
  }

  async getById(analysisId: number): Promise<Analysis> {
    const { data } = await this.apolloClient.query({
      query: ANALYSIS_QUERY,
      variables: { id: analysisId },
      fetchPolicy: 'network-only',
    });

    if (!data.analysis) {
      throw new Error(`Analysis with id ${analysisId} not found`);
    }

    return this.mapToEntity(data.analysis);
  }

  async getByStockId(stockId: number, limit?: number): Promise<Analysis[]> {
    const { data } = await this.apolloClient.query({
      query: ANALYSES_QUERY,
      variables: {
        stockId: stockId, // GraphQL query parameter name
        limit: limit || 10,
        offset: 0,
      },
      fetchPolicy: 'network-only',
    });

    return (data.analyses || []).map((a: any) => this.mapToEntity(a));
  }

  async getByUserId(userId: number, limit?: number): Promise<Analysis[]> {
    const { data } = await this.apolloClient.query({
      query: ANALYSES_QUERY,
      variables: {
        limit: limit || 10,
        offset: 0,
      },
    });

    // Filter by user_id on client side (or backend should handle this)
    return (data.analyses || [])
      .filter((a: any) => a.user_id === userId)
      .map((a: any) => this.mapToEntity(a));
  }

  async update(analysisId: number, data: Partial<Analysis>): Promise<Analysis> {
    // GraphQL doesn't have update mutation yet, would need to add it
    // For now, return the existing analysis
    return await this.getById(analysisId);
  }

  private mapToEntity(gqlAnalysis: any): Analysis {
    // Handle both snake_case (from backend) and camelCase (if converted)
    const stockId = gqlAnalysis.stockId ?? gqlAnalysis.stock_id;
    const userId = gqlAnalysis.userId ?? gqlAnalysis.user_id;
    const analysisType = (gqlAnalysis.analysisType || gqlAnalysis.analysis_type || '').toLowerCase();
    const status = (gqlAnalysis.status || '').toLowerCase();
    const modelName = gqlAnalysis.modelName ?? gqlAnalysis.model_name;
    const createdAt = gqlAnalysis.createdAt || gqlAnalysis.created_at;
    const completedAt = gqlAnalysis.completedAt || gqlAnalysis.completed_at;

    return {
      id: gqlAnalysis.id,
      stockId,
      userId,
      analysisType: analysisType as 'technical' | 'fundamental' | 'sentiment' | 'comprehensive',
      prompt: gqlAnalysis.prompt || '',
      result: gqlAnalysis.result,
      confidence: gqlAnalysis.confidence ? parseFloat(String(gqlAnalysis.confidence)) : undefined,
      status: status as 'pending' | 'in_progress' | 'completed' | 'failed',
      provider: gqlAnalysis.provider,
      modelName,
      createdAt: new Date(createdAt),
      completedAt: completedAt ? new Date(completedAt) : undefined,
    };
  }
}

