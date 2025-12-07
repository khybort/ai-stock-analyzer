/**
 * Repository Interface: Auth
 * Clean Architecture - Domain Layer
 */
import { User, UserCredentials, AuthTokens } from '../entities/User';

export interface IAuthRepository {
  login(credentials: UserCredentials): Promise<{ user: User; tokens: AuthTokens }>;
  register(credentials: UserCredentials): Promise<{ user: User; tokens: AuthTokens }>;
  refreshToken(refreshToken: string): Promise<AuthTokens>;
  logout(): Promise<void>;
  getCurrentUser(): Promise<User>;
}

