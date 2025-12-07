/**
 * Auth Repository Implementation
 * Clean Architecture - Infrastructure Layer
 */
import { IAuthRepository } from '@/domain/repositories/IAuthRepository';
import { User, UserCredentials, AuthTokens } from '@/domain/entities/User';
import { ApiClient } from '../clients/ApiClient';

export class AuthRepository implements IAuthRepository {
  constructor(private apiClient: ApiClient) {}

  async login(credentials: UserCredentials): Promise<{ user: User; tokens: AuthTokens }> {
    const formData = new FormData();
    formData.append('username', credentials.email);
    formData.append('password', credentials.password);

    const response = await this.apiClient.instance.post('/api/v1/auth/login', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });

    return {
      user: response.data.user,
      tokens: {
        accessToken: response.data.access_token,
        refreshToken: response.data.refresh_token,
        expiresIn: response.data.expires_in || 900,
      },
    };
  }

  async register(credentials: UserCredentials): Promise<{ user: User; tokens: AuthTokens }> {
    const response = await this.apiClient.instance.post('/api/v1/auth/register', {
      email: credentials.email,
      password: credentials.password,
      confirm_password: credentials.password, // Use same password for confirmation
    });

    return {
      user: response.data.user,
      tokens: {
        accessToken: response.data.access_token,
        refreshToken: response.data.refresh_token,
        expiresIn: response.data.expires_in || 900,
      },
    };
  }

  async refreshToken(refreshToken: string): Promise<AuthTokens> {
    const response = await this.apiClient.instance.post('/api/v1/auth/refresh', {
      refresh_token: refreshToken,
    });

    return {
      accessToken: response.data.access_token,
      refreshToken: response.data.refresh_token,
      expiresIn: response.data.expires_in || 900,
    };
  }

  async logout(): Promise<void> {
    await this.apiClient.instance.post('/api/v1/auth/logout');
  }

  async getCurrentUser(): Promise<User> {
    const response = await this.apiClient.instance.get('/api/v1/auth/me');
    return response.data;
  }
}

