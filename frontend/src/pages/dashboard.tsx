/**
 * Dashboard Page - Modern Trading Platform
 * Portfolio overview, signals, and quick actions
 */
import { useEffect, memo, useState } from 'react';
import { useRouter } from 'next/router';
import Link from 'next/link';
import dynamic from 'next/dynamic';
import MainLayout from '@/presentation/layouts/MainLayout';
import { useAuthStore } from '@/application/stores/authStore';
import { DashboardRepository, DashboardSummary, DashboardStats } from '@/infrastructure/repositories/DashboardRepository';
import { ApiClient } from '@/infrastructure/clients/ApiClient';
import { AuthService } from '@/infrastructure/services/AuthService';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { WebSocketClient } from '@/infrastructure/clients/WebSocketClient';
import { Skeleton } from '@/presentation/components/common/Skeleton';

const authService = new AuthService();
const apiClient = new ApiClient(process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000', authService);
const dashboardRepository = new DashboardRepository(apiClient);

// Utility function for currency formatting
const formatCurrency = (value: number) => {
  return new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' }).format(value);
};

// Portfolio Summary interface
interface PortfolioSummary {
  totalValue: number;
  cashBalance: number;
  dailyPnl: number;
  dailyPnlPercent: number;
  weeklyPnl?: number;
  weeklyPnlPercent?: number;
  monthlyPnl?: number;
  monthlyPnlPercent?: number;
  quarterlyPnl?: number;
  quarterlyPnlPercent?: number;
  totalPnl?: number;
  totalPnlPercent?: number;
  positionsCount: number;
  winningPositions?: number;
  losingPositions?: number;
  bestPerformer?: string;
  worstPerformer?: string;
  bestPerformerPnlPercent?: number | null;
  worstPerformerPnlPercent?: number | null;
}

// Signal interface
interface Signal {
  id: number;
  stockSymbol: string;
  signalType: string;
  strength: number;
  confidence: number;
}

// P&L Card with Period Filter
const PnlCard = memo(({ portfolio, portfolioLoading }: { portfolio?: PortfolioSummary; portfolioLoading: boolean }) => {
  const [selectedPeriod, setSelectedPeriod] = useState<'daily' | 'weekly' | 'monthly' | 'quarterly'>('daily');

  const getPnlData = () => {
    switch (selectedPeriod) {
      case 'daily':
        return {
          label: "Today's P&L",
          pnl: portfolio?.dailyPnl || 0,
          pnlPercent: portfolio?.dailyPnlPercent || 0,
        };
      case 'weekly':
        return {
          label: "This Week's P&L",
          pnl: portfolio?.weeklyPnl || 0,
          pnlPercent: portfolio?.weeklyPnlPercent || 0,
        };
      case 'monthly':
        return {
          label: "This Month's P&L",
          pnl: portfolio?.monthlyPnl || 0,
          pnlPercent: portfolio?.monthlyPnlPercent || 0,
        };
      case 'quarterly':
        return {
          label: "3-Month P&L",
          pnl: portfolio?.quarterlyPnl || 0,
          pnlPercent: portfolio?.quarterlyPnlPercent || 0,
        };
    }
  };

  const pnlData = getPnlData();

  return (
    <div className="bg-slate-800/50 rounded-xl p-6 border border-slate-700/50">
      {portfolioLoading ? (
        <Skeleton className="h-16 w-full bg-slate-700" />
      ) : (
        <>
          <div className="flex items-center justify-between mb-4">
            <p className="text-slate-400 text-sm">{pnlData.label}</p>
            <div className="flex gap-1 bg-slate-900/50 rounded-lg p-1">
              {(['daily', 'weekly', 'monthly', 'quarterly'] as const).map((period) => (
                <button
                  key={period}
                  onClick={() => setSelectedPeriod(period)}
                  className={`px-2 py-1 text-xs font-medium rounded transition-colors ${
                    selectedPeriod === period
                      ? 'bg-indigo-600 text-white'
                      : 'text-slate-400 hover:text-white'
                  }`}
                >
                  {period === 'daily' ? '1D' : period === 'weekly' ? '1W' : period === 'monthly' ? '1M' : '3M'}
                </button>
              ))}
            </div>
          </div>
          <p className={`text-3xl font-bold font-mono mt-2 ${
            pnlData.pnl >= 0 ? 'text-emerald-400' : 'text-red-400'
          }`}>
            {pnlData.pnl >= 0 ? '+' : ''}{formatCurrency(pnlData.pnl)}
          </p>
          <p className={`text-sm mt-1 ${
            pnlData.pnlPercent >= 0 ? 'text-emerald-400' : 'text-red-400'
          }`}>
            ({pnlData.pnlPercent >= 0 ? '+' : ''}{pnlData.pnlPercent.toFixed(2)}%)
          </p>
        </>
      )}
    </div>
  );
});
PnlCard.displayName = 'PnlCard';

export default function DashboardPage() {
  const router = useRouter();
  const { isAuthenticated, refreshUser, user } = useAuthStore();
  const queryClient = useQueryClient();

  // Fetch dashboard summary
  const { data: dashboardSummary, isLoading: summaryLoading } = useQuery<DashboardSummary>({
    queryKey: ['dashboard', 'summary'],
    queryFn: () => dashboardRepository.getSummary(),
    enabled: !!user?.id,
    staleTime: 30000,
  });

  // Fetch portfolio summary with real-time updates
  const { data: portfolio, isLoading: portfolioLoading } = useQuery<PortfolioSummary>({
    queryKey: ['portfolio', 'summary'],
    queryFn: async () => {
      const response = await apiClient.instance.get('/wallet/portfolio/summary');
      return {
        totalValue: parseFloat(response.data.total_value),
        cashBalance: parseFloat(response.data.cash_balance),
        dailyPnl: parseFloat(response.data.daily_pnl),
        dailyPnlPercent: parseFloat(response.data.daily_pnl_percent),
        weeklyPnl: parseFloat(response.data.weekly_pnl || '0'),
        weeklyPnlPercent: parseFloat(response.data.weekly_pnl_percent || '0'),
        monthlyPnl: parseFloat(response.data.monthly_pnl || '0'),
        monthlyPnlPercent: parseFloat(response.data.monthly_pnl_percent || '0'),
        quarterlyPnl: parseFloat(response.data.quarterly_pnl || '0'),
        quarterlyPnlPercent: parseFloat(response.data.quarterly_pnl_percent || '0'),
        totalPnl: parseFloat(response.data.total_pnl || '0'),
        totalPnlPercent: parseFloat(response.data.total_pnl_percent || '0'),
        positionsCount: response.data.positions_count,
        winningPositions: response.data.winning_positions || 0,
        losingPositions: response.data.losing_positions || 0,
        bestPerformer: response.data.best_performer,
        worstPerformer: response.data.worst_performer,
        bestPerformerPnlPercent: response.data.best_performer_pnl_percent ? parseFloat(response.data.best_performer_pnl_percent) : null,
        worstPerformerPnlPercent: response.data.worst_performer_pnl_percent ? parseFloat(response.data.worst_performer_pnl_percent) : null,
      };
    },
    enabled: !!user?.id,
    staleTime: 10000, // 10 seconds for more frequent updates
    refetchInterval: 30000, // Auto-refresh every 30 seconds
  });

  // Fetch urgent signals with real-time updates
  const { data: signals, isLoading: signalsLoading } = useQuery<Signal[]>({
    queryKey: ['signals', 'urgent'],
    queryFn: async () => {
      const response = await apiClient.instance.get('/portfolios/signals?limit=5');
      const allSignals = [
        ...(response.data.strong_signals || []).map((s: any) => ({
          id: s.id,
          stockSymbol: s.stock_symbol,
          signalType: s.signal_type,
          strength: s.strength,
          confidence: parseFloat(s.confidence),
        })),
        ...(response.data.recent_signals || []).slice(0, 3).map((s: any) => ({
          id: s.id,
          stockSymbol: s.stock_symbol,
          signalType: s.signal_type,
          strength: s.strength,
          confidence: parseFloat(s.confidence),
        })),
      ];
      // Remove duplicates
      const unique = allSignals.filter((s, i, self) => 
        i === self.findIndex(t => t.stockSymbol === s.stockSymbol)
      );
      return unique.slice(0, 5);
    },
    enabled: !!user?.id,
    staleTime: 30000, // 30 seconds
    refetchInterval: 60000, // Auto-refresh every minute
  });

  // WebSocket for real-time portfolio updates
  useEffect(() => {
    if (!isAuthenticated || !user?.id) return;

    const wsUrl = process.env.NEXT_PUBLIC_WS_URL || 'ws://localhost:8000';
    const client = new WebSocketClient(wsUrl, authService);

    client.connect()
      .then(() => {
        // Listen for portfolio updates
        client.on('price_update', (data: any) => {
          // Trigger refetch of portfolio data
          if (portfolio) {
            // Optimistically update if needed
            queryClient.invalidateQueries(['portfolio', 'summary']);
          }
        });

        client.on('analysis_update', () => {
          queryClient.invalidateQueries(['signals', 'urgent']);
        });
      })
      .catch((error) => {
        console.error('Dashboard WebSocket connection failed:', error);
      });

    return () => {
      client.disconnect();
    };
  }, [isAuthenticated, user?.id, portfolio, queryClient, authService]);
  
  useEffect(() => {
    if (!isAuthenticated) {
      router.push('/login');
      return;
    }
    refreshUser();
  }, [isAuthenticated, router, refreshUser]);

  if (!isAuthenticated) {
    return null;
  }

  const getSignalColor = (type: string) => {
    if (type === 'strong_buy' || type === 'buy') return 'text-emerald-400 bg-emerald-500/20';
    if (type === 'strong_sell' || type === 'sell') return 'text-red-400 bg-red-500/20';
    return 'text-amber-400 bg-amber-500/20';
  };

  return (
    <MainLayout>
      <div className="min-h-screen bg-gradient-to-b from-slate-900 via-slate-900 to-slate-800 py-8">
        <div className="max-w-7xl mx-auto px-4">
          {/* Welcome Header */}
          <div className="mb-8">
            <h1 className="text-3xl font-bold text-white">
              Welcome back, {user?.email?.split('@')[0] || 'Trader'} 👋
            </h1>
            <p className="text-slate-400 mt-1">Here's your portfolio overview</p>
          </div>

          {/* Portfolio Overview Cards */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
            {/* Total Value */}
            <div className="bg-gradient-to-br from-indigo-600 to-purple-700 rounded-xl p-6">
              {portfolioLoading ? (
                <Skeleton className="h-16 w-full bg-white/20" />
              ) : (
                <>
                  <p className="text-white/80 text-sm">Total Portfolio Value</p>
                  <p className="text-3xl font-bold text-white font-mono mt-2">
                    {formatCurrency(portfolio?.totalValue || 0)}
                  </p>
                  {portfolio?.totalPnlPercent !== undefined && (
                    <p className={`text-sm mt-1 ${
                      (portfolio.totalPnlPercent || 0) >= 0 ? 'text-emerald-200' : 'text-red-200'
                    }`}>
                      Total: {(portfolio.totalPnlPercent || 0) >= 0 ? '+' : ''}{(portfolio.totalPnlPercent || 0).toFixed(2)}%
                    </p>
                  )}
                </>
              )}
            </div>

            {/* P&L with Period Filter */}
            <PnlCard portfolio={portfolio} portfolioLoading={portfolioLoading} />

            {/* Cash Balance */}
            <div className="bg-slate-800/50 rounded-xl p-6 border border-slate-700/50">
              {portfolioLoading ? (
                <Skeleton className="h-16 w-full bg-slate-700" />
              ) : (
                <>
                  <p className="text-slate-400 text-sm">Cash Available</p>
                  <p className="text-3xl font-bold text-white font-mono mt-2">
                    {formatCurrency(portfolio?.cashBalance || 0)}
                  </p>
                  {portfolio?.positionsCount !== undefined && portfolio.positionsCount > 0 && (
                    <p className="text-xs text-slate-500 mt-1">
                      {portfolio.positionsCount} position{portfolio.positionsCount !== 1 ? 's' : ''}
                    </p>
                  )}
                </>
              )}
            </div>

            {/* Win/Loss Ratio */}
            <div className="bg-slate-800/50 rounded-xl p-6 border border-slate-700/50">
              {portfolioLoading ? (
                <Skeleton className="h-16 w-full bg-slate-700" />
              ) : (
                <>
                  <p className="text-slate-400 text-sm">Win/Loss Ratio</p>
                  <div className="flex items-center gap-4 mt-2">
                    <div className="flex-1">
                      <p className="text-2xl font-bold text-emerald-400">
                        {portfolio?.winningPositions || 0}
                      </p>
                      <p className="text-xs text-slate-500">Winning</p>
                    </div>
                    <div className="w-px h-8 bg-slate-700" />
                    <div className="flex-1">
                      <p className="text-2xl font-bold text-red-400">
                        {portfolio?.losingPositions || 0}
                      </p>
                      <p className="text-xs text-slate-500">Losing</p>
                    </div>
                  </div>
                  {portfolio?.bestPerformer && (
                    <p className="text-xs text-emerald-400 mt-2 truncate">
                      🏆 Best: {portfolio.bestPerformer} {portfolio.bestPerformerPnlPercent !== null && portfolio.bestPerformerPnlPercent !== undefined ? `(${(portfolio.bestPerformerPnlPercent || 0) >= 0 ? '+' : ''}${(portfolio.bestPerformerPnlPercent || 0).toFixed(1)}%)` : ''}
                    </p>
                  )}
                  {portfolio?.worstPerformer && (
                    <p className="text-xs text-red-400 truncate">
                      📉 Worst: {portfolio.worstPerformer} {portfolio.worstPerformerPnlPercent !== null && portfolio.worstPerformerPnlPercent !== undefined ? `(${(portfolio.worstPerformerPnlPercent || 0).toFixed(1)}%)` : ''}
                    </p>
                  )}
                </>
              )}
            </div>
          </div>

          {/* Two Column Layout */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
            {/* Trading Signals */}
            <div className="bg-slate-800/50 rounded-xl border border-slate-700/50 overflow-hidden">
              <div className="p-4 border-b border-slate-700/50 flex items-center justify-between">
                <h2 className="text-lg font-semibold text-white flex items-center gap-2">
                  🚨 Hot Signals
                </h2>
                <Link href="/signals" className="text-sm text-indigo-400 hover:text-indigo-300">
                  View All →
                </Link>
              </div>
              {signalsLoading ? (
                <div className="p-4 space-y-3">
                  {[1, 2, 3].map((i) => (
                    <Skeleton key={i} className="h-16 w-full bg-slate-700" />
                  ))}
                </div>
              ) : signals && signals.length > 0 ? (
                <div className="divide-y divide-slate-700/50">
                  {signals.map((signal) => (
                    <Link
                      key={signal.id}
                      href={`/stocks/${signal.stockSymbol}`}
                      className="flex items-center justify-between p-4 hover:bg-slate-700/30 transition-colors"
                    >
                      <div className="flex items-center gap-3">
                        <span className={`px-3 py-1 rounded-full text-sm font-semibold ${getSignalColor(signal.signalType)}`}>
                          {signal.signalType.replace('_', ' ').toUpperCase()}
                        </span>
                        <span className="text-white font-semibold">{signal.stockSymbol}</span>
                      </div>
                      <div className="text-right">
                        <p className="text-white font-bold">{signal.strength}/10</p>
                        <p className="text-slate-400 text-xs">{(signal.confidence * 100).toFixed(0)}% conf</p>
                      </div>
                    </Link>
                  ))}
                </div>
              ) : (
                <div className="p-8 text-center">
                  <p className="text-slate-400">No signals yet. Run AI analyses to generate signals.</p>
                  <Link href="/stocks" className="text-indigo-400 hover:text-indigo-300 text-sm mt-2 inline-block">
                    Search Stocks →
                  </Link>
                </div>
              )}
            </div>

            {/* Recent Recommendations */}
            <div className="bg-slate-800/50 rounded-xl border border-slate-700/50 overflow-hidden">
              <div className="p-4 border-b border-slate-700/50 flex items-center justify-between">
                <h2 className="text-lg font-semibold text-white flex items-center gap-2">
                  💡 Latest Recommendations
                </h2>
                <Link href="/analysis" className="text-sm text-indigo-400 hover:text-indigo-300">
                  View All →
                </Link>
              </div>
              {summaryLoading ? (
                <div className="p-4 space-y-3">
                  {[1, 2, 3].map((i) => (
                    <Skeleton key={i} className="h-20 w-full bg-slate-700" />
                  ))}
                </div>
              ) : dashboardSummary?.latestRecommendations && dashboardSummary.latestRecommendations.length > 0 ? (
                <div className="divide-y divide-slate-700/50">
                  {dashboardSummary.latestRecommendations.slice(0, 3).map((rec) => (
                    <div key={rec.id} className="p-4">
                      <div className="flex items-center justify-between mb-2">
                        <span className={`px-3 py-1 rounded-full text-sm font-semibold ${getSignalColor(rec.recommendationType)}`}>
                          {rec.recommendationType.replace('_', ' ').toUpperCase()}
                        </span>
                        <span className="text-white font-bold">{parseFloat(String(rec.score)).toFixed(1)}/10</span>
                      </div>
                      <p className="text-slate-300 text-sm line-clamp-2">{rec.reasoning}</p>
                      <p className="text-slate-500 text-xs mt-2">
                        {new Date(rec.createdAt).toLocaleDateString()}
                      </p>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="p-8 text-center">
                  <p className="text-slate-400">No recommendations yet</p>
                  <Link href="/analysis/create" className="text-indigo-400 hover:text-indigo-300 text-sm mt-2 inline-block">
                    Create Analysis →
                  </Link>
                </div>
              )}
            </div>
          </div>

          {/* Quick Actions */}
          <div className="bg-gradient-to-r from-slate-800 to-slate-800/50 rounded-xl p-6 border border-slate-700/50">
            <h2 className="text-lg font-semibold text-white mb-4">⚡ Quick Actions</h2>
            <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-4">
              <Link
                href="/stocks"
                className="bg-slate-700/50 hover:bg-slate-700 rounded-xl p-4 text-center transition-colors"
              >
                <span className="block text-2xl mb-2">🔍</span>
                <span className="text-sm text-slate-300">Search Stocks</span>
              </Link>
              <Link
                href="/wallet"
                className="bg-slate-700/50 hover:bg-slate-700 rounded-xl p-4 text-center transition-colors"
              >
                <span className="block text-2xl mb-2">💰</span>
                <span className="text-sm text-slate-300">Wallet</span>
              </Link>
              <Link
                href="/signals"
                className="bg-slate-700/50 hover:bg-slate-700 rounded-xl p-4 text-center transition-colors"
              >
                <span className="block text-2xl mb-2">🚨</span>
                <span className="text-sm text-slate-300">Signals</span>
              </Link>
              <Link
                href="/famous-portfolios"
                className="bg-slate-700/50 hover:bg-slate-700 rounded-xl p-4 text-center transition-colors"
              >
                <span className="block text-2xl mb-2">👑</span>
                <span className="text-sm text-slate-300">Famous Portfolios</span>
              </Link>
              <Link
                href="/analysis/create"
                className="bg-slate-700/50 hover:bg-slate-700 rounded-xl p-4 text-center transition-colors"
              >
                <span className="block text-2xl mb-2">🤖</span>
                <span className="text-sm text-slate-300">New Analysis</span>
              </Link>
              <Link
                href="/profile"
                className="bg-slate-700/50 hover:bg-slate-700 rounded-xl p-4 text-center transition-colors"
              >
                <span className="block text-2xl mb-2">👤</span>
                <span className="text-sm text-slate-300">Profile</span>
              </Link>
            </div>
          </div>

          {/* Stats Grid */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-8">
            <div className="bg-slate-800/30 rounded-lg p-4 text-center">
              <p className="text-2xl font-bold text-white">{dashboardSummary?.totalWatchedStocks || 0}</p>
              <p className="text-sm text-slate-400">Stocks Tracked</p>
            </div>
            <div className="bg-slate-800/30 rounded-lg p-4 text-center">
              <p className="text-2xl font-bold text-white">{dashboardSummary?.totalAnalyses || 0}</p>
              <p className="text-sm text-slate-400">Total Analyses</p>
            </div>
            <div className="bg-slate-800/30 rounded-lg p-4 text-center">
              <p className="text-2xl font-bold text-amber-400">{dashboardSummary?.pendingAnalyses || 0}</p>
              <p className="text-sm text-slate-400">Pending</p>
            </div>
            <div className="bg-slate-800/30 rounded-lg p-4 text-center">
              <p className="text-2xl font-bold text-indigo-400">{dashboardSummary?.activeSchedules || 0}</p>
              <p className="text-sm text-slate-400">Active Schedules</p>
            </div>
          </div>
        </div>
      </div>
    </MainLayout>
  );
}
