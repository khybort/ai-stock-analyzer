/**
 * Next.js App Component
 * Wires the design-system providers, fonts, and global query/auth context.
 */
import type { AppProps } from 'next/app';
import Head from 'next/head';
import { Hanken_Grotesk, JetBrains_Mono } from 'next/font/google';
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
import { ThemeProvider } from '@/design-system/providers/ThemeProvider';

const hanken = Hanken_Grotesk({
  subsets: ['latin'],
  weight: ['400', '500', '600', '700', '800', '900'],
  variable: '--font-hanken',
  display: 'swap',
});

const jetbrainsMono = JetBrains_Mono({
  subsets: ['latin'],
  weight: ['500', '600'],
  variable: '--font-jetbrains',
  display: 'swap',
});

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 2,
      staleTime: 30 * 1000,
      gcTime: 5 * 60 * 1000,
    },
    mutations: {
      retry: 1,
    },
  },
});

const authService = new AuthService();
const apolloClient = createApolloClient(authService);

const PageLoadingIndicator = () => (
  <div className="fixed top-0 left-0 right-0 z-50">
    <div
      className="h-1 bg-primary"
      style={{ animation: 'loading 1s ease-in-out infinite' }}
    />
    <style jsx>{`
      @keyframes loading {
        0% {
          width: 0%;
          margin-left: 0;
        }
        50% {
          width: 70%;
          margin-left: 15%;
        }
        100% {
          width: 0%;
          margin-left: 100%;
        }
      }
    `}</style>
  </div>
);

export default function App({ Component, pageProps }: AppProps) {
  const router = useRouter();
  const [isPageLoading, setIsPageLoading] = useState(false);
  const { initialize } = useAuthStore();

  useEffect(() => {
    initialize();
  }, [initialize]);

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
    <>
      <Head>
        <link
          rel="stylesheet"
          href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:opsz,wght,FILL,GRAD@20..48,100..700,0..1,-50..200&display=swap"
        />
        <meta name="theme-color" content="#0b1326" />
      </Head>
      <div className={`${hanken.variable} ${jetbrainsMono.variable}`}>
        <ThemeProvider defaultTheme="dark" defaultDensity="comfortable">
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
                      background: 'var(--color-surface-container)',
                      color: 'var(--color-on-surface)',
                      border: '1px solid var(--color-outline-variant)',
                      borderRadius: 'var(--radius-xl)',
                      boxShadow: 'var(--shadow-popover)',
                      padding: '12px 16px',
                      fontSize: '14px',
                    },
                    success: {
                      iconTheme: {
                        primary: 'var(--color-price-up)',
                        secondary: 'var(--color-on-surface)',
                      },
                    },
                    error: {
                      iconTheme: {
                        primary: 'var(--color-error)',
                        secondary: 'var(--color-on-surface)',
                      },
                    },
                    loading: {
                      iconTheme: {
                        primary: 'var(--color-primary)',
                        secondary: 'var(--color-on-surface)',
                      },
                    },
                  }}
                />
              </QueryClientProvider>
            </ApolloProvider>
          </ErrorBoundary>
        </ThemeProvider>
      </div>
    </>
  );
}
