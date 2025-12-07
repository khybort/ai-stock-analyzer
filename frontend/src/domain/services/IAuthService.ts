/**
 * Service Interface: Auth
 * Clean Architecture - Domain Layer
 */
import { AuthTokens } from '../entities/User';

export interface IAuthService {
  storeTokens(tokens: AuthTokens): Promise<void>;
  getAccessToken(): Promise<string | null>;
  getRefreshToken(): Promise<string | null>;
  clearTokens(): Promise<void>;
  isTokenExpired(token: string): boolean;
}

