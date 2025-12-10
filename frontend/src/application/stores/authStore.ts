/**
 * Auth Store (Zustand)
 * Clean Architecture - Application Layer
 */
import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import { User, UserRole } from '@/domain/entities/User';
import { AuthService } from '@/infrastructure/services/AuthService';
import { ApiClient } from '@/infrastructure/clients/ApiClient';
import { AuthRepository } from '@/infrastructure/repositories/AuthRepository';
import { LoginUseCase } from '../use-cases/auth/LoginUseCase';

interface AuthState {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  error: string | null;
  login: (email: string, password: string, rememberMe?: boolean) => Promise<void>;
  register: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
  initialize: () => Promise<void>;
  clearError: () => void;
}

const authService = new AuthService();
const apiClient = new ApiClient(process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000', authService);
const authRepository = new AuthRepository(apiClient);
const loginUseCase = new LoginUseCase(authRepository, authService);

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      user: null,
      isAuthenticated: false,
      isLoading: true, // Start with true to check auth on initialization
      error: null,

      login: async (email: string, password: string, rememberMe: boolean = false) => {
        // Store remember me preference for Zustand persist
        if (typeof window !== 'undefined') {
          localStorage.setItem('zustand_remember_me', rememberMe.toString());
        }
        set({ isLoading: true, error: null });
        try {
          const { user } = await loginUseCase.execute({ email, password, rememberMe });
          set({
            user,
            isAuthenticated: true,
            isLoading: false,
            error: null,
          });
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.message || 'Login failed',
            isAuthenticated: false,
            user: null,
          });
          throw error;
        }
      },

      register: async (email: string, password: string) => {
        set({ isLoading: true, error: null });
        try {
          const { user, tokens } = await authRepository.register({ email, password });
          await authService.storeTokens(tokens);
          set({
            user,
            isAuthenticated: true,
            isLoading: false,
            error: null,
          });
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.message || 'Registration failed',
            isAuthenticated: false,
            user: null,
          });
          throw error;
        }
      },

      logout: async () => {
        try {
          await authRepository.logout();
        } catch (error) {
          // Continue with logout even if API call fails
        } finally {
          await authService.clearTokens();
          // Clear remember me preference
          if (typeof window !== 'undefined') {
            localStorage.removeItem('zustand_remember_me');
            localStorage.removeItem('auth-storage');
            sessionStorage.removeItem('auth-storage');
          }
          set({
            user: null,
            isAuthenticated: false,
            error: null,
          });
        }
      },

      refreshUser: async () => {
        try {
          const user = await authRepository.getCurrentUser();
          set({ user, isAuthenticated: true, isLoading: false });
        } catch (error) {
          // Token invalid or expired - clear auth state
          const token = await authService.getAccessToken();
          if (!token) {
            // No token at all - clear everything
            set({ isAuthenticated: false, user: null, isLoading: false });
          } else {
            // Token exists but invalid - try refresh
            const refreshToken = await authService.getRefreshToken();
            if (refreshToken) {
              try {
                const newTokens = await authRepository.refreshToken(refreshToken);
                await authService.storeTokens(newTokens);
                const user = await authRepository.getCurrentUser();
                set({ user, isAuthenticated: true, isLoading: false });
              } catch (refreshError) {
                // Refresh failed - clear everything
                await authService.clearTokens();
                set({ isAuthenticated: false, user: null, isLoading: false });
              }
            } else {
              // No refresh token - clear everything
              await authService.clearTokens();
              set({ isAuthenticated: false, user: null, isLoading: false });
            }
          }
        }
      },
      
      // Initialize auth state on store creation
      initialize: async () => {
        if (typeof window === 'undefined') {
          set({ isLoading: false });
          return;
        }
        
        const token = await authService.getAccessToken();
        if (token) {
          // Token exists - verify it's valid by fetching user
          try {
            await get().refreshUser();
          } catch (error) {
            // Token invalid - already handled in refreshUser
            set({ isLoading: false });
          }
        } else {
          // No token - not authenticated
          set({ isLoading: false, isAuthenticated: false, user: null });
        }
      },

      clearError: () => set({ error: null }),
    }),
    {
      name: 'auth-storage',
      partialize: (state) => ({ user: state.user, isAuthenticated: state.isAuthenticated }),
      storage: {
        getItem: (name) => {
          if (typeof window === 'undefined') return null;
          // Use the same storage as tokens
          const rememberMe = localStorage.getItem('zustand_remember_me') === 'true' ||
                            localStorage.getItem('remember_me') === 'true';
          const storage = rememberMe ? localStorage : sessionStorage;
          const value = storage.getItem(name);
          return value ? JSON.parse(value) : null;
        },
        setItem: (name, value) => {
          if (typeof window === 'undefined') return;
          const rememberMe = localStorage.getItem('zustand_remember_me') === 'true' ||
                            localStorage.getItem('remember_me') === 'true';
          const storage = rememberMe ? localStorage : sessionStorage;
          storage.setItem(name, JSON.stringify(value));
        },
        removeItem: (name) => {
          if (typeof window === 'undefined') return;
          localStorage.removeItem(name);
          sessionStorage.removeItem(name);
        },
      },
    }
  )
);

