/**
 * Auth Hook
 * Clean Architecture - Presentation Layer
 */
import { useEffect } from 'react';
import { useRouter } from 'next/router';
import { useAuthStore } from '@/application/stores/authStore';

export function useAuth(redirectTo?: string) {
  const router = useRouter();
  const { isAuthenticated, user, isLoading, refreshUser, initialize } = useAuthStore();

  // Initialize auth on mount if not already initialized
  useEffect(() => {
    if (isLoading === undefined || isLoading === true) {
      initialize();
    }
  }, [initialize, isLoading]);

  // Only redirect after loading is complete
  useEffect(() => {
    if (!isLoading && !isAuthenticated && redirectTo) {
      router.push(redirectTo);
    }
  }, [isAuthenticated, isLoading, redirectTo, router]);

  // Refresh user data if authenticated (but not on every render)
  useEffect(() => {
    if (isAuthenticated && user) {
      // Only refresh if user data seems stale (optional optimization)
      refreshUser();
    }
  }, [isAuthenticated]); // Only run when isAuthenticated changes, not on every render

  return {
    user,
    isAuthenticated,
    isLoading,
  };
}

