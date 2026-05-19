/**
 * API Client
 * Clean Architecture - Infrastructure Layer
 */
import axios, { AxiosInstance, AxiosError } from 'axios';
import { IAuthService } from '@/domain/services/IAuthService';

export class ApiClient {
  private client: AxiosInstance;
  private authService: IAuthService;

  constructor(baseURL: string, authService: IAuthService) {
    this.authService = authService;
    
    // Ensure baseURL includes /api/v1 prefix
    const apiBaseURL = baseURL.endsWith('/api/v1') 
      ? baseURL 
      : `${baseURL}/api/v1`;
    
    this.client = axios.create({
      baseURL: apiBaseURL,
      headers: {
        'Content-Type': 'application/json',
      },
    });

    this.setupInterceptors();
  }

  private setupInterceptors(): void {
    // Request interceptor - Add auth token
    this.client.interceptors.request.use(
      async (config) => {
        const token = await this.authService.getAccessToken();
        if (token) {
          config.headers.Authorization = `Bearer ${token}`;
        }
        return config;
      },
      (error) => Promise.reject(error)
    );

    // Response interceptor - Handle token refresh
    this.client.interceptors.response.use(
      (response) => response,
      async (error: AxiosError) => {
        const originalRequest = error.config as any;

        if (error.response?.status === 401 && !originalRequest._retry) {
          originalRequest._retry = true;

          const refreshToken = await this.authService.getRefreshToken();
          if (refreshToken) {
            try {
              const response = await axios.post(`${this.client.defaults.baseURL}/auth/refresh`, {
                refresh_token: refreshToken,
              });

              const { access_token, refresh_token } = response.data;
              await this.authService.storeTokens({
                accessToken: access_token,
                refreshToken: refresh_token,
                expiresIn: response.data.expires_in || 900,
              });

              originalRequest.headers.Authorization = `Bearer ${access_token}`;
              return this.client(originalRequest);
            } catch (refreshError) {
              // Refresh failed → session is gone, kick to login.
              await this.authService.clearTokens();
              if (typeof window !== 'undefined' && !window.location.pathname.startsWith('/login')) {
                window.location.href = '/login';
              }
              return Promise.reject(refreshError);
            }
          }

          // No refresh token to try — treat as logged out.
          await this.authService.clearTokens();
          if (typeof window !== 'undefined' && !window.location.pathname.startsWith('/login')) {
            window.location.href = '/login';
          }
        }

        return Promise.reject(error);
      }
    );
  }

  get instance(): AxiosInstance {
    return this.client;
  }
}

