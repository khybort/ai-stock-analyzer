/**
 * Profile Page - Modern Design with Portfolio Stats
 */
import { useState } from 'react';
import { useRouter } from 'next/router';
import MainLayout from '@/presentation/layouts/MainLayout';
import { useAuth } from '@/presentation/hooks/useAuth';
import { useAuthStore } from '@/application/stores/authStore';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { ApiClient } from '@/infrastructure/clients/ApiClient';
import { AuthService } from '@/infrastructure/services/AuthService';
import Button from '@/presentation/components/common/Button';
import { notificationService } from '@/infrastructure/services/NotificationService';
import { Skeleton } from '@/presentation/components/common/Skeleton';

const authService = new AuthService();
const apiClient = new ApiClient(process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000', authService);

interface WalletData {
  id: number;
  balance: number;
  totalDeposited: number;
  totalWithdrawn: number;
  createdAt: string;
}

interface PortfolioSummary {
  totalValue: number;
  cashBalance: number;
  positionsValue: number;
  totalPnl: number;
  totalPnlPercent: number;
  dailyPnl: number;
  dailyPnlPercent: number;
  weeklyPnl: number;
  weeklyPnlPercent: number;
  positionsCount: number;
  winningPositions: number;
  losingPositions: number;
}

interface Position {
  id: number;
  stockSymbol: string;
  stockName: string;
  shares: number;
  averageCost: number;
  currentPrice?: number;
  currentValue?: number;
  unrealizedPnl?: number;
  unrealizedPnlPercent?: number;
}

// Transform snake_case to camelCase
function transformWallet(data: any): WalletData {
  return {
    id: data.id,
    balance: parseFloat(data.balance),
    totalDeposited: parseFloat(data.total_deposited),
    totalWithdrawn: parseFloat(data.total_withdrawn),
    createdAt: data.created_at,
  };
}

function transformPortfolio(data: any): PortfolioSummary {
  return {
    totalValue: parseFloat(data.total_value),
    cashBalance: parseFloat(data.cash_balance),
    positionsValue: parseFloat(data.positions_value),
    totalPnl: parseFloat(data.total_pnl),
    totalPnlPercent: parseFloat(data.total_pnl_percent),
    dailyPnl: parseFloat(data.daily_pnl),
    dailyPnlPercent: parseFloat(data.daily_pnl_percent),
    weeklyPnl: parseFloat(data.weekly_pnl),
    weeklyPnlPercent: parseFloat(data.weekly_pnl_percent),
    positionsCount: data.positions_count,
    winningPositions: data.winning_positions,
    losingPositions: data.losing_positions,
  };
}

function transformPosition(data: any): Position {
  return {
    id: data.id,
    stockSymbol: data.stock_symbol,
    stockName: data.stock_name,
    shares: parseFloat(data.shares),
    averageCost: parseFloat(data.average_cost),
    currentPrice: data.current_price ? parseFloat(data.current_price) : undefined,
    currentValue: data.current_value ? parseFloat(data.current_value) : undefined,
    unrealizedPnl: data.unrealized_pnl ? parseFloat(data.unrealized_pnl) : undefined,
    unrealizedPnlPercent: data.unrealized_pnl_percent ? parseFloat(data.unrealized_pnl_percent) : undefined,
  };
}

export default function ProfilePage() {
  useAuth('/login');
  const router = useRouter();
  const queryClient = useQueryClient();
  const { user, logout } = useAuthStore();
  const [depositAmount, setDepositAmount] = useState('');
  const [showDepositModal, setShowDepositModal] = useState(false);

  // Fetch wallet
  const { data: wallet, isLoading: walletLoading } = useQuery<WalletData>({
    queryKey: ['wallet'],
    queryFn: async () => {
      const response = await apiClient.instance.get('/wallet');
      return transformWallet(response.data);
    },
  });

  // Fetch portfolio summary
  const { data: portfolio, isLoading: portfolioLoading } = useQuery<PortfolioSummary>({
    queryKey: ['portfolio', 'summary'],
    queryFn: async () => {
      const response = await apiClient.instance.get('/wallet/portfolio/summary');
      return transformPortfolio(response.data);
    },
  });

  // Fetch positions
  const { data: positions, isLoading: positionsLoading } = useQuery<Position[]>({
    queryKey: ['positions'],
    queryFn: async () => {
      const response = await apiClient.instance.get('/wallet/positions');
      return response.data.map(transformPosition);
    },
  });

  // Deposit mutation
  const depositMutation = useMutation({
    mutationFn: async (amount: number) => {
      const response = await apiClient.instance.post('/wallet/deposit', { amount });
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['wallet'] });
      queryClient.invalidateQueries({ queryKey: ['portfolio'] });
      notificationService.success('Deposit successful!');
      setShowDepositModal(false);
      setDepositAmount('');
    },
    onError: (error: any) => {
      notificationService.error(error.response?.data?.detail || 'Deposit failed');
    },
  });

  const handleDeposit = () => {
    const amount = parseFloat(depositAmount);
    if (isNaN(amount) || amount <= 0) {
      notificationService.error('Please enter a valid amount');
      return;
    }
    depositMutation.mutate(amount);
  };

  const handleLogout = async () => {
    await logout();
    router.push('/login');
  };

  const formatCurrency = (value: number) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD',
    }).format(value);
  };

  const formatPercent = (value: number) => {
    const sign = value >= 0 ? '+' : '';
    return `${sign}${value.toFixed(2)}%`;
  };

  return (
    <MainLayout>
      <div className="min-h-screen bg-gradient-to-b from-slate-900 via-slate-900 to-slate-800 py-8">
        <div className="max-w-6xl mx-auto px-4">
          {/* Profile Header */}
          <div className="bg-gradient-to-r from-indigo-600 to-purple-600 rounded-2xl p-8 mb-8">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-6">
                <div className="w-20 h-20 bg-white/20 rounded-full flex items-center justify-center text-4xl">
                  👤
                </div>
                <div>
                  <h1 className="text-3xl font-bold text-white">
                    {user?.email?.split('@')[0] || 'User'}
                  </h1>
                  <p className="text-white/80">{user?.email}</p>
                  <span className="inline-block mt-2 px-3 py-1 bg-white/20 rounded-full text-sm text-white">
                    {user?.role === 'premium' ? '⭐ Premium' : '🆓 Free Plan'}
                  </span>
                </div>
              </div>
              <div className="flex gap-3">
                <Button onClick={() => router.push('/settings')} variant="secondary">
                  ⚙️ Settings
                </Button>
                <Button onClick={handleLogout} variant="secondary">
                  Logout
                </Button>
              </div>
            </div>
          </div>

          {/* Portfolio Overview */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-8">
            {/* Total Value Card */}
            <div className="bg-slate-800/50 rounded-xl p-6 border border-slate-700/50">
              <p className="text-slate-400 text-sm mb-2">Total Portfolio Value</p>
              {portfolioLoading ? (
                <Skeleton className="h-10 w-40 bg-slate-700" />
              ) : (
                <>
                  <p className="text-4xl font-bold text-white font-mono">
                    {formatCurrency(portfolio?.totalValue || 0)}
                  </p>
                  <div className="flex items-center gap-4 mt-3">
                    <span className={`text-sm font-semibold ${(portfolio?.totalPnl || 0) >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
                      {formatCurrency(portfolio?.totalPnl || 0)}
                    </span>
                    <span className={`text-sm ${(portfolio?.totalPnlPercent || 0) >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
                      ({formatPercent(portfolio?.totalPnlPercent || 0)})
                    </span>
                  </div>
                </>
              )}
            </div>

            {/* Cash Balance */}
            <div className="bg-slate-800/50 rounded-xl p-6 border border-slate-700/50">
              <p className="text-slate-400 text-sm mb-2">Cash Balance</p>
              {walletLoading ? (
                <Skeleton className="h-10 w-40 bg-slate-700" />
              ) : (
                <>
                  <p className="text-4xl font-bold text-white font-mono">
                    {formatCurrency(wallet?.balance || 0)}
                  </p>
                  <Button
                    onClick={() => setShowDepositModal(true)}
                    variant="primary"
                    size="sm"
                    className="mt-3"
                  >
                    💵 Deposit Funds
                  </Button>
                </>
              )}
            </div>

            {/* Daily P&L */}
            <div className="bg-slate-800/50 rounded-xl p-6 border border-slate-700/50">
              <p className="text-slate-400 text-sm mb-2">Today's P&L</p>
              {portfolioLoading ? (
                <Skeleton className="h-10 w-40 bg-slate-700" />
              ) : (
                <>
                  <p className={`text-4xl font-bold font-mono ${(portfolio?.dailyPnl || 0) >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
                    {formatCurrency(portfolio?.dailyPnl || 0)}
                  </p>
                  <p className={`text-sm mt-2 ${(portfolio?.dailyPnlPercent || 0) >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
                    {formatPercent(portfolio?.dailyPnlPercent || 0)} today
                  </p>
                </>
              )}
            </div>
          </div>

          {/* Stats Grid */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
            <div className="bg-slate-800/30 rounded-lg p-4 text-center">
              <p className="text-2xl font-bold text-white">{portfolio?.positionsCount || 0}</p>
              <p className="text-sm text-slate-400">Positions</p>
            </div>
            <div className="bg-slate-800/30 rounded-lg p-4 text-center">
              <p className="text-2xl font-bold text-emerald-400">{portfolio?.winningPositions || 0}</p>
              <p className="text-sm text-slate-400">Winning</p>
            </div>
            <div className="bg-slate-800/30 rounded-lg p-4 text-center">
              <p className="text-2xl font-bold text-red-400">{portfolio?.losingPositions || 0}</p>
              <p className="text-sm text-slate-400">Losing</p>
            </div>
            <div className="bg-slate-800/30 rounded-lg p-4 text-center">
              <p className={`text-2xl font-bold ${(portfolio?.weeklyPnl || 0) >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
                {formatPercent(portfolio?.weeklyPnlPercent || 0)}
              </p>
              <p className="text-sm text-slate-400">Weekly</p>
            </div>
          </div>

          {/* Positions */}
          <div className="bg-slate-800/50 rounded-xl border border-slate-700/50 overflow-hidden">
            <div className="p-6 border-b border-slate-700/50">
              <h2 className="text-xl font-semibold text-white flex items-center gap-2">
                📊 Your Positions
              </h2>
            </div>
            
            {positionsLoading ? (
              <div className="p-6 space-y-4">
                {[1, 2, 3].map((i) => (
                  <Skeleton key={i} className="h-16 w-full bg-slate-700" />
                ))}
              </div>
            ) : positions && positions.length > 0 ? (
              <div className="divide-y divide-slate-700/50">
                {positions.map((position) => (
                  <div
                    key={position.id}
                    className="p-4 hover:bg-slate-700/20 transition-colors cursor-pointer"
                    onClick={() => router.push(`/stocks/${position.stockSymbol}`)}
                  >
                    <div className="flex items-center justify-between">
                      <div>
                        <p className="font-semibold text-white">{position.stockSymbol}</p>
                        <p className="text-sm text-slate-400">{position.stockName}</p>
                        <p className="text-xs text-slate-500">
                          {position.shares} shares @ {formatCurrency(position.averageCost)}
                        </p>
                      </div>
                      <div className="text-right">
                        <p className="font-mono text-white">
                          {position.currentValue ? formatCurrency(position.currentValue) : '—'}
                        </p>
                        {position.unrealizedPnl !== undefined && (
                          <p className={`text-sm ${position.unrealizedPnl >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
                            {formatCurrency(position.unrealizedPnl)} ({formatPercent(position.unrealizedPnlPercent || 0)})
                          </p>
                        )}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="p-12 text-center">
                <div className="text-5xl mb-4">📈</div>
                <p className="text-slate-400 mb-4">No positions yet</p>
                <Button onClick={() => router.push('/stocks')} variant="primary">
                  Start Trading
                </Button>
              </div>
            )}
          </div>

          {/* Quick Links */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-8">
            <button
              onClick={() => router.push('/wallet')}
              className="bg-slate-800/50 hover:bg-slate-700/50 rounded-xl p-6 text-center transition-colors border border-slate-700/50"
            >
              <span className="text-3xl">💰</span>
              <p className="mt-2 text-white font-medium">Wallet</p>
            </button>
            <button
              onClick={() => router.push('/signals')}
              className="bg-slate-800/50 hover:bg-slate-700/50 rounded-xl p-6 text-center transition-colors border border-slate-700/50"
            >
              <span className="text-3xl">🚨</span>
              <p className="mt-2 text-white font-medium">Signals</p>
            </button>
            <button
              onClick={() => router.push('/famous-portfolios')}
              className="bg-slate-800/50 hover:bg-slate-700/50 rounded-xl p-6 text-center transition-colors border border-slate-700/50"
            >
              <span className="text-3xl">👑</span>
              <p className="mt-2 text-white font-medium">Famous Portfolios</p>
            </button>
            <button
              onClick={() => router.push('/analysis')}
              className="bg-slate-800/50 hover:bg-slate-700/50 rounded-xl p-6 text-center transition-colors border border-slate-700/50"
            >
              <span className="text-3xl">🤖</span>
              <p className="mt-2 text-white font-medium">AI Analysis</p>
            </button>
          </div>
        </div>
      </div>

      {/* Deposit Modal */}
      {showDepositModal && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50">
          <div className="bg-slate-800 rounded-2xl p-8 max-w-md w-full mx-4 border border-slate-700">
            <h2 className="text-2xl font-bold text-white mb-6">Deposit Virtual Funds</h2>
            <div className="mb-6">
              <label className="block text-sm text-slate-400 mb-2">Amount (USD)</label>
              <input
                type="number"
                value={depositAmount}
                onChange={(e) => setDepositAmount(e.target.value)}
                placeholder="10000"
                className="w-full bg-slate-900 border border-slate-700 rounded-lg px-4 py-3 text-white text-xl font-mono focus:outline-none focus:border-indigo-500"
              />
              <p className="text-xs text-slate-500 mt-2">This is virtual money for paper trading</p>
            </div>
            <div className="flex gap-3">
              <Button
                onClick={handleDeposit}
                variant="primary"
                className="flex-1"
                disabled={depositMutation.isPending}
              >
                {depositMutation.isPending ? 'Processing...' : 'Deposit'}
              </Button>
              <Button
                onClick={() => setShowDepositModal(false)}
                variant="secondary"
                className="flex-1"
              >
                Cancel
              </Button>
            </div>
          </div>
        </div>
      )}
    </MainLayout>
  );
}

