/**
 * Watchlist Page
 * Clean Architecture - Presentation Layer
 */
import { useState } from 'react';
import { useRouter } from 'next/router';
import MainLayout from '@/presentation/layouts/MainLayout';
import { useAuth } from '@/presentation/hooks/useAuth';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { ApiClient } from '@/infrastructure/clients/ApiClient';
import { AuthService } from '@/infrastructure/services/AuthService';
import { WatchlistRepository, WatchlistItem } from '@/infrastructure/repositories/WatchlistRepository';
import Button from '@/presentation/components/common/Button';
import { notificationService } from '@/infrastructure/services/NotificationService';
import { Skeleton } from '@/presentation/components/common/Skeleton';

const authService = new AuthService();
const apiClient = new ApiClient(process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000', authService);
const watchlistRepository = new WatchlistRepository(apiClient);

export default function WatchlistPage() {
  useAuth('/login');
  const router = useRouter();
  const queryClient = useQueryClient();

  const { data: watchlist, isLoading, refetch } = useQuery<WatchlistItem[]>({
    queryKey: ['watchlist'],
    queryFn: () => watchlistRepository.getWatchlist(100),
    staleTime: 30000, // 30 seconds
  });

  const removeMutation = useMutation({
    mutationFn: (stockId: number) => watchlistRepository.removeFromWatchlist(stockId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['watchlist'] });
      notificationService.success('Removed from watchlist');
    },
    onError: (error: any) => {
      notificationService.error(error.response?.data?.detail || 'Failed to remove from watchlist');
    },
  });

  const handleRemove = (stockId: number) => {
    if (confirm('Remove this stock from your watchlist?')) {
      removeMutation.mutate(stockId);
    }
  };

  const handleStockClick = (symbol: string) => {
    router.push(`/stocks/${symbol}`);
  };

  if (isLoading) {
    return (
      <MainLayout>
        <div className="min-h-screen bg-gradient-to-b from-slate-900 to-slate-800 py-8">
          <div className="max-w-6xl mx-auto px-4">
            <Skeleton className="h-10 w-64 mb-8 bg-slate-700" />
            <div className="space-y-4">
              {[1, 2, 3, 4, 5].map((i) => (
                <Skeleton key={i} className="h-20 w-full bg-slate-700" />
              ))}
            </div>
          </div>
        </div>
      </MainLayout>
    );
  }

  return (
    <MainLayout>
      <div className="min-h-screen bg-gradient-to-b from-slate-900 to-slate-800 py-8">
        <div className="max-w-6xl mx-auto px-4">
          {/* Header */}
          <div className="mb-8">
            <h1 className="text-4xl font-bold text-white mb-2">⭐ Watchlist</h1>
            <p className="text-slate-400">
              Track your favorite stocks and get real-time updates
            </p>
            {watchlist && watchlist.length > 0 && (
              <p className="text-slate-500 text-sm mt-2">
                {watchlist.length} {watchlist.length === 1 ? 'stock' : 'stocks'} in your watchlist
              </p>
            )}
          </div>

          {/* Watchlist Items */}
          {!watchlist || watchlist.length === 0 ? (
            <div className="bg-slate-800/50 rounded-xl p-12 border border-slate-700/50 text-center">
              <div className="text-6xl mb-4">⭐</div>
              <h2 className="text-2xl font-semibold text-white mb-2">Your watchlist is empty</h2>
              <p className="text-slate-400 mb-6">
                Start tracking stocks by adding them to your watchlist from any stock detail page
              </p>
              <Button
                onClick={() => router.push('/stocks')}
                variant="primary"
              >
                Browse Stocks
              </Button>
            </div>
          ) : (
            <div className="space-y-4">
              {watchlist.map((item) => (
                <div
                  key={item.id}
                  className="bg-slate-800/50 rounded-xl p-6 border border-slate-700/50 hover:border-slate-600/50 transition-all cursor-pointer group"
                  onClick={() => item.stockSymbol && handleStockClick(item.stockSymbol)}
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-4 flex-1">
                      <div className="w-12 h-12 bg-gradient-to-br from-indigo-500 to-purple-600 rounded-lg flex items-center justify-center text-white font-bold text-lg">
                        {item.stockSymbol?.[0] || '?'}
                      </div>
                      <div className="flex-1">
                        <h3 className="text-xl font-semibold text-white group-hover:text-indigo-400 transition-colors">
                          {item.stockSymbol || 'Unknown'}
                        </h3>
                        <p className="text-slate-400 text-sm">
                          {item.stockName || 'Stock name not available'}
                        </p>
                        <p className="text-slate-500 text-xs mt-1">
                          Added {new Date(item.createdAt).toLocaleDateString()}
                        </p>
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      <Button
                        onClick={(e) => {
                          e.stopPropagation();
                          handleStockClick(item.stockSymbol || '');
                        }}
                        variant="secondary"
                        size="sm"
                      >
                        View
                      </Button>
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          handleRemove(item.stockId);
                        }}
                        className="px-4 py-2 bg-red-600/20 hover:bg-red-600/30 text-red-400 rounded-lg transition-colors text-sm font-medium"
                        disabled={removeMutation.isPending}
                      >
                        {removeMutation.isPending ? '...' : 'Remove'}
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </MainLayout>
  );
}

