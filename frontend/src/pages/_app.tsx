/**
 * Next.js App Component - Optimized
 * Clean Architecture - Presentation Layer
 */
import type { AppProps } from 'next/app';
import { useEffect, useState } from 'react';
import { useRouter } from 'next/router';
import '@/presentation/styles/globals.css';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ApolloProvider } from '@apollo/client';
import { ErrorBoundary } from '@/presentation/components/common/ErrorBoundary';
import { Toaster } from 'react-hot-toast';
import { createApolloClient } from '@/infrastructure/graphql/client';
import { AuthService } from '@/infrastructure/services/AuthService';
import { useAuthStore } from '@/application/stores/authStore';

// Optimized QueryClient with better defaults
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 2,
      staleTime: 30 * 1000, // 30 seconds
      gcTime: 5 * 60 * 1000, // 5 minutes (formerly cacheTime)
    },
    mutations: {
      retry: 1,
    },
  },
});

// Initialize Apollo Client
const authService = new AuthService();
const apolloClient = createApolloClient(authService);

// Page Loading Indicator
const PageLoadingIndicator = () => (
  <div className="fixed top-0 left-0 right-0 z-50">
    <div className="h-1 bg-indigo-600 animate-pulse" style={{
      animation: 'loading 1s ease-in-out infinite',
    }} />
    <style jsx>{`
      @keyframes loading {
        0% { width: 0%; margin-left: 0; }
        50% { width: 70%; margin-left: 15%; }
        100% { width: 0%; margin-left: 100%; }
      }
    `}</style>
  </div>
);

export default function App({ Component, pageProps }: AppProps) {
  const router = useRouter();
  const [isPageLoading, setIsPageLoading] = useState(false);
  const { initialize } = useAuthStore();

  // Initialize auth state on app mount
  useEffect(() => {
    initialize();
  }, [initialize]);

  // Handle page loading state
  useEffect(() => {
    const handleStart = () => setIsPageLoading(true);
    const handleComplete = () => setIsPageLoading(false);

    router.events.on('routeChangeStart', handleStart);
    router.events.on('routeChangeComplete', handleComplete);
    router.events.on('routeChangeError', handleComplete);

    return () => {
      router.events.off('routeChangeStart', handleStart);
      router.events.off('routeChangeComplete', handleComplete);
      router.events.off('routeChangeError', handleComplete);
    };
  }, [router]);

  return (
    <ErrorBoundary>
      <ApolloProvider client={apolloClient}>
        <QueryClientProvider client={queryClient}>
          {isPageLoading && <PageLoadingIndicator />}
          <Component {...pageProps} />
          <Toaster
            position="top-right"
            toastOptions={{
              duration: 3000,
              style: {
                background: '#fff',
                color: '#1f2937',
                borderRadius: '12px',
                boxShadow: '0 10px 40px -10px rgba(0, 0, 0, 0.2)',
                padding: '12px 16px',
                fontSize: '14px',
              },
              success: {
                iconTheme: {
                  primary: '#10b981',
                  secondary: '#fff',
                },
                style: {
                  border: '1px solid #d1fae5',
                  background: '#ecfdf5',
                },
              },
              error: {
                iconTheme: {
                  primary: '#ef4444',
                  secondary: '#fff',
                },
                style: {
                  border: '1px solid #fecaca',
                  background: '#fef2f2',
                },
              },
              loading: {
                iconTheme: {
                  primary: '#6366f1',
                  secondary: '#fff',
                },
              },
            }}
          />
        </QueryClientProvider>
      </ApolloProvider>
    </ErrorBoundary>
  );
}
