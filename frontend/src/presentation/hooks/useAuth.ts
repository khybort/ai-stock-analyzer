/**
 * Auth Hook
 * Clean Architecture - Presentation Layer
 */
import { useEffect } from 'react';
import { useRouter } from 'next/router';
import { useAuthStore } from '@/application/stores/authStore';

export function useAuth(redirectTo?: string) {
  const router = useRouter();
  const { isAuthenticated, user, isLoading, refreshUser } = useAuthStore();

  useEffect(() => {
    if (!isLoading && !isAuthenticated && redirectTo) {
      router.push(redirectTo);
    }
  }, [isAuthenticated, isLoading, redirectTo, router]);

  useEffect(() => {
    if (isAuthenticated) {
      refreshUser();
    }
  }, [isAuthenticated, refreshUser]);

  return {
    user,
    isAuthenticated,
    isLoading,
  };
}

