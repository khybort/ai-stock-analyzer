/**
 * Financials Repository Implementation
 * Clean Architecture - Infrastructure Layer
 */
import { FinancialsData } from '@/domain/entities/Financials';
import { ApiClient } from '../clients/ApiClient';

export class FinancialsRepository {
  constructor(private apiClient: ApiClient) {}

  async getFinancials(symbol: string, currentPrice?: number): Promise<FinancialsData> {
    const params: Record<string, any> = {};
    if (currentPrice !== undefined) {
      params.current_price = currentPrice;
    }

    const response = await this.apiClient.instance.get(`/stocks/${symbol}/financials`, {
      params,
    });

    return response.data as FinancialsData;
  }
}
