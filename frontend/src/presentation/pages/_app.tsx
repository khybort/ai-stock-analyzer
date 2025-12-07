/**
 * Next.js App Component
 * Clean Architecture - Presentation Layer
 */
import type { AppProps } from 'next/app';
import '@/presentation/styles/globals.css';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ApolloProvider } from '@apollo/client';
import { ErrorBoundary } from '@/presentation/components/common/ErrorBoundary';
import { Toaster } from 'react-hot-toast';
import { createApolloClient } from '@/infrastructure/graphql/client';
import { AuthService } from '@/infrastructure/services/AuthService';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 1,
      staleTime: 5 * 60 * 1000, // 5 minutes
    },
  },
});

// Initialize Apollo Client
const authService = new AuthService();
const apolloClient = createApolloClient(authService);

export default function App({ Component, pageProps }: AppProps) {
  return (
    <ErrorBoundary>
      <ApolloProvider client={apolloClient}>
        <QueryClientProvider client={queryClient}>
          <Component {...pageProps} />
          <Toaster position="top-right" />
        </QueryClientProvider>
      </ApolloProvider>
    </ErrorBoundary>
  );
}

