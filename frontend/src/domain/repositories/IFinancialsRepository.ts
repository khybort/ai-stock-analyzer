/**
 * Repository Interface: Financials
 * Clean Architecture - Domain Layer
 */
import { FinancialsData } from '../entities/Financials';

export interface IFinancialsRepository {
  getFinancials(symbol: string, currentPrice?: number): Promise<FinancialsData>;
}
