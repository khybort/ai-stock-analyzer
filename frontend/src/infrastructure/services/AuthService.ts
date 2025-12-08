/**
 * Auth Service Implementation
 * Clean Architecture - Infrastructure Layer
 * 
 * Remember Me:
 * - true: Uses localStorage (persists after browser close)
 * - false: Uses sessionStorage (cleared when browser closes)
 */
import { IAuthService } from '@/domain/services/IAuthService';
import { AuthTokens } from '@/domain/entities/User';

export class AuthService implements IAuthService {
  private readonly ACCESS_TOKEN_KEY = 'access_token';
  private readonly REFRESH_TOKEN_KEY = 'refresh_token';
  private readonly TOKEN_EXPIRY_KEY = 'token_expiry';
  private readonly REMEMBER_ME_KEY = 'remember_me';

  private getStorage(): Storage | null {
    if (typeof window === 'undefined') return null;
    
    // Check if remember me was set
    const rememberMe = localStorage.getItem(this.REMEMBER_ME_KEY) === 'true';
    return rememberMe ? localStorage : sessionStorage;
  }

  async storeTokens(tokens: AuthTokens, rememberMe: boolean = true): Promise<void> {
    if (typeof window === 'undefined') return;

    // Store remember me preference in localStorage (always persists)
    localStorage.setItem(this.REMEMBER_ME_KEY, rememberMe.toString());
    
    // Choose storage based on remember me
    const storage = rememberMe ? localStorage : sessionStorage;
    
    storage.setItem(this.ACCESS_TOKEN_KEY, tokens.accessToken);
    storage.setItem(this.REFRESH_TOKEN_KEY, tokens.refreshToken);
    
    const expiryTime = Date.now() + tokens.expiresIn * 1000;
    storage.setItem(this.TOKEN_EXPIRY_KEY, expiryTime.toString());
  }

  async getAccessToken(): Promise<string | null> {
    if (typeof window === 'undefined') return null;
    
    // Try localStorage first (remember me), then sessionStorage
    return localStorage.getItem(this.ACCESS_TOKEN_KEY) || 
           sessionStorage.getItem(this.ACCESS_TOKEN_KEY);
  }

  async getRefreshToken(): Promise<string | null> {
    if (typeof window === 'undefined') return null;
    
    return localStorage.getItem(this.REFRESH_TOKEN_KEY) || 
           sessionStorage.getItem(this.REFRESH_TOKEN_KEY);
  }

  async clearTokens(): Promise<void> {
    if (typeof window === 'undefined') return;

    // Clear from both storages
    localStorage.removeItem(this.ACCESS_TOKEN_KEY);
    localStorage.removeItem(this.REFRESH_TOKEN_KEY);
    localStorage.removeItem(this.TOKEN_EXPIRY_KEY);
    localStorage.removeItem(this.REMEMBER_ME_KEY);
    
    sessionStorage.removeItem(this.ACCESS_TOKEN_KEY);
    sessionStorage.removeItem(this.REFRESH_TOKEN_KEY);
    sessionStorage.removeItem(this.TOKEN_EXPIRY_KEY);
  }

  isTokenExpired(token: string): boolean {
    try {
      const payload = JSON.parse(atob(token.split('.')[1]));
      const expiry = payload.exp * 1000;
      return Date.now() >= expiry;
    } catch {
      return true;
    }
  }
  
  isRememberMeEnabled(): boolean {
    if (typeof window === 'undefined') return false;
    return localStorage.getItem(this.REMEMBER_ME_KEY) === 'true';
  }
}

