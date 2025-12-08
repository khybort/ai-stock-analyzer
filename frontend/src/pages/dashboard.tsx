/**
 * Dashboard Page - Modern Trading Platform
 * Portfolio overview, signals, and quick actions
 */
import { useEffect, memo } from 'react';
import { useRouter } from 'next/router';
import Link from 'next/link';
import dynamic from 'next/dynamic';
import MainLayout from '@/presentation/layouts/MainLayout';
import { useAuthStore } from '@/application/stores/authStore';
import { DashboardRepository, DashboardSummary, DashboardStats } from '@/infrastructure/repositories/DashboardRepository';
import { ApiClient } from '@/infrastructure/clients/ApiClient';
import { AuthService } from '@/infrastructure/services/AuthService';
import { useQuery } from '@tanstack/react-query';
import { Skeleton } from '@/presentation/components/common/Skeleton';

const authService = new AuthService();
const apiClient = new ApiClient(process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000', authService);
const dashboardRepository = new DashboardRepository(apiClient);

// Portfolio Summary interface
interface PortfolioSummary {
  totalValue: number;
  cashBalance: number;
  dailyPnl: number;
  dailyPnlPercent: number;
  positionsCount: number;
}

// Signal interface
interface Signal {
  id: number;
  stockSymbol: string;
  signalType: string;
  strength: number;
  confidence: number;
}

export default function DashboardPage() {
  const router = useRouter();
  const { isAuthenticated, refreshUser, user } = useAuthStore();

  // Fetch dashboard summary
  const { data: dashboardSummary, isLoading: summaryLoading } = useQuery<DashboardSummary>({
    queryKey: ['dashboard', 'summary'],
    queryFn: () => dashboardRepository.getSummary(),
    enabled: !!user?.id,
    staleTime: 30000,
  });

  // Fetch portfolio summary
  const { data: portfolio, isLoading: portfolioLoading } = useQuery<PortfolioSummary>({
    queryKey: ['portfolio', 'summary'],
    queryFn: async () => {
      const response = await apiClient.instance.get('/wallet/portfolio/summary');
      return {
        totalValue: parseFloat(response.data.total_value),
        cashBalance: parseFloat(response.data.cash_balance),
        dailyPnl: parseFloat(response.data.daily_pnl),
        dailyPnlPercent: parseFloat(response.data.daily_pnl_percent),
        positionsCount: response.data.positions_count,
      };
    },
    enabled: !!user?.id,
    staleTime: 30000,
  });

  // Fetch urgent signals
  const { data: signals, isLoading: signalsLoading } = useQuery<Signal[]>({
    queryKey: ['signals', 'urgent'],
    queryFn: async () => {
      const response = await apiClient.instance.get('/portfolios/signals?limit=5');
      return response.data.strong_signals.map((s: any) => ({
        id: s.id,
        stockSymbol: s.stock_symbol,
        signalType: s.signal_type,
        strength: s.strength,
        confidence: parseFloat(s.confidence),
      }));
    },
    enabled: !!user?.id,
    staleTime: 60000,
  });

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

  const formatCurrency = (value: number) => {
    return new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' }).format(value);
  };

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
                </>
              )}
            </div>

            {/* Daily P&L */}
            <div className="bg-slate-800/50 rounded-xl p-6 border border-slate-700/50">
              {portfolioLoading ? (
                <Skeleton className="h-16 w-full bg-slate-700" />
              ) : (
                <>
                  <p className="text-slate-400 text-sm">Today's P&L</p>
                  <p className={`text-3xl font-bold font-mono mt-2 ${
                    (portfolio?.dailyPnl || 0) >= 0 ? 'text-emerald-400' : 'text-red-400'
                  }`}>
                    {(portfolio?.dailyPnl || 0) >= 0 ? '+' : ''}{formatCurrency(portfolio?.dailyPnl || 0)}
                  </p>
                  <p className={`text-sm mt-1 ${
                    (portfolio?.dailyPnlPercent || 0) >= 0 ? 'text-emerald-400' : 'text-red-400'
                  }`}>
                    ({(portfolio?.dailyPnlPercent || 0) >= 0 ? '+' : ''}{(portfolio?.dailyPnlPercent || 0).toFixed(2)}%)
                  </p>
                </>
              )}
            </div>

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
                </>
              )}
            </div>

            {/* Positions */}
            <div className="bg-slate-800/50 rounded-xl p-6 border border-slate-700/50">
              {portfolioLoading ? (
                <Skeleton className="h-16 w-full bg-slate-700" />
              ) : (
                <>
                  <p className="text-slate-400 text-sm">Open Positions</p>
                  <p className="text-3xl font-bold text-white mt-2">
                    {portfolio?.positionsCount || 0}
                  </p>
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
