/**
 * Wallet Page - Trading & Transaction History
 * With deposit functionality and weekly limits
 */
import { useState } from 'react';
import { useRouter } from 'next/router';
import MainLayout from '@/presentation/layouts/MainLayout';
import { useAuth } from '@/presentation/hooks/useAuth';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { ApiClient } from '@/infrastructure/clients/ApiClient';
import { AuthService } from '@/infrastructure/services/AuthService';
import Button from '@/presentation/components/common/Button';
import { notificationService } from '@/infrastructure/services/NotificationService';
import { Skeleton } from '@/presentation/components/common/Skeleton';
import StockSearchAutocomplete from '@/presentation/components/common/StockSearchAutocomplete';

const authService = new AuthService();
const apiClient = new ApiClient(process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000', authService);

interface Wallet {
  balance: number;
  totalDeposited: number;
  weeklyDepositUsed: number;
  weeklyDepositRemaining: number | null;
  isAdmin: boolean;
}

interface Transaction {
  id: number;
  transactionType: string;
  amount: number;
  stockSymbol?: string;
  shares?: number;
  pricePerShare?: number;
  status: string;
  description?: string;
  createdAt: string;
}

interface Position {
  id: number;
  stockSymbol: string;
  stockName: string;
  shares: number;
  averageCost: number;
  currentPrice: number | null;
  currentValue: number | null;
  unrealizedPnl: number | null;
  unrealizedPnlPercent: number | null;
}

function transformPosition(data: any): Position {
  return {
    id: data.id,
    stockSymbol: data.stock_symbol,
    stockName: data.stock_name,
    shares: parseFloat(data.shares),
    averageCost: parseFloat(data.average_cost),
    currentPrice: data.current_price != null ? parseFloat(data.current_price) : null,
    currentValue: data.current_value != null ? parseFloat(data.current_value) : null,
    unrealizedPnl: data.unrealized_pnl != null ? parseFloat(data.unrealized_pnl) : null,
    unrealizedPnlPercent:
      data.unrealized_pnl_percent != null ? parseFloat(data.unrealized_pnl_percent) : null,
  };
}

interface PortfolioSummary {
  totalValue: number;
  cashBalance: number;
  positionsValue: number;
  totalPnl: number;
  totalPnlPercent: number;
  dailyPnl: number;
  dailyPnlPercent: number;
  positionsCount: number;
  winningPositions: number;
  losingPositions: number;
}

function transformPortfolioSummary(data: any): PortfolioSummary {
  return {
    totalValue: parseFloat(data.total_value || '0'),
    cashBalance: parseFloat(data.cash_balance || '0'),
    positionsValue: parseFloat(data.positions_value || '0'),
    totalPnl: parseFloat(data.total_pnl || '0'),
    totalPnlPercent: parseFloat(data.total_pnl_percent || '0'),
    dailyPnl: parseFloat(data.daily_pnl || '0'),
    dailyPnlPercent: parseFloat(data.daily_pnl_percent || '0'),
    positionsCount: Number(data.positions_count || 0),
    winningPositions: Number(data.winning_positions || 0),
    losingPositions: Number(data.losing_positions || 0),
  };
}

function transformTransaction(data: any): Transaction {
  return {
    id: data.id,
    transactionType: data.transaction_type,
    amount: parseFloat(data.amount),
    stockSymbol: data.stock_symbol,
    shares: data.shares ? parseFloat(data.shares) : undefined,
    pricePerShare: data.price_per_share ? parseFloat(data.price_per_share) : undefined,
    status: data.status,
    description: data.description,
    createdAt: data.created_at,
  };
}

export default function WalletPage() {
  useAuth('/login');
  const router = useRouter();
  const queryClient = useQueryClient();

  const [tradeMode, setTradeMode] = useState<'buy' | 'sell'>('buy');
  const [selectedStock, setSelectedStock] = useState<any>(null);
  const [shares, setShares] = useState('');
  const [showTradeModal, setShowTradeModal] = useState(false);
  const [showDepositModal, setShowDepositModal] = useState(false);
  const [depositAmount, setDepositAmount] = useState('');

  // Fetch wallet with weekly limit info
  const { data: wallet, isLoading: walletLoading } = useQuery<Wallet>({
    queryKey: ['wallet'],
    queryFn: async () => {
      const response = await apiClient.instance.get('/wallet');
      return {
        balance: parseFloat(response.data.balance),
        totalDeposited: parseFloat(response.data.total_deposited),
        weeklyDepositUsed: parseFloat(response.data.weekly_deposit_used || '0'),
        weeklyDepositRemaining: response.data.weekly_deposit_remaining ? parseFloat(response.data.weekly_deposit_remaining) : null,
        isAdmin: response.data.is_admin || false,
      };
    },
    refetchInterval: 30_000,
  });

  // Fetch transactions
  const { data: transactions, isLoading: txLoading } = useQuery<Transaction[]>({
    queryKey: ['transactions'],
    queryFn: async () => {
      const response = await apiClient.instance.get('/wallet/transactions?limit=50');
      return response.data.map(transformTransaction);
    },
    refetchInterval: 30_000,
  });

  // Fetch positions — used both for the sell dropdown AND the positions
  // table on the main wallet view. Polls every 15s so current_price /
  // unrealized P/L stay fresh while the page is open.
  const { data: positions } = useQuery<Position[]>({
    queryKey: ['positions'],
    queryFn: async () => {
      const response = await apiClient.instance.get('/wallet/positions');
      return response.data.map(transformPosition);
    },
    refetchInterval: 15_000,
  });

  // Portfolio-wide P/L (cash + positions, daily/total). Same 15s cadence so
  // the headline card stays consistent with the positions table.
  const { data: portfolio } = useQuery<PortfolioSummary>({
    queryKey: ['portfolio', 'summary'],
    queryFn: async () => {
      const response = await apiClient.instance.get('/wallet/portfolio/summary');
      return transformPortfolioSummary(response.data);
    },
    refetchInterval: 15_000,
  });

  // For the BUY trade modal we need a live price for the selected symbol so
  // we can show the Estimated total before the user submits. Disabled when
  // the modal is closed or no stock is selected.
  const buyPriceQuery = useQuery<number | null>({
    queryKey: ['stock', 'price', selectedStock?.symbol],
    enabled: showTradeModal && tradeMode === 'buy' && Boolean(selectedStock?.symbol),
    queryFn: async () => {
      const response = await apiClient.instance.get(`/stocks/${selectedStock.symbol}/price`);
      const raw = response.data?.price ?? response.data?.current_price ?? null;
      return raw != null ? Number(raw) : null;
    },
    refetchInterval: showTradeModal && tradeMode === 'buy' ? 10_000 : false,
  });

  // Buy mutation
  const buyMutation = useMutation({
    mutationFn: async (data: { stockSymbol: string; shares: number }) => {
      const response = await apiClient.instance.post('/wallet/buy', {
        stock_symbol: data.stockSymbol,
        shares: data.shares,
      });
      return response.data;
    },
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['wallet'] });
      queryClient.invalidateQueries({ queryKey: ['positions'] });
      queryClient.invalidateQueries({ queryKey: ['transactions'] });
      notificationService.success(data.message);
      setShowTradeModal(false);
      resetForm();
    },
    onError: (error: any) => {
      notificationService.error(error.response?.data?.detail || 'Trade failed');
    },
  });

  // Sell mutation
  const sellMutation = useMutation({
    mutationFn: async (data: { stockSymbol: string; shares: number }) => {
      const response = await apiClient.instance.post('/wallet/sell', {
        stock_symbol: data.stockSymbol,
        shares: data.shares,
      });
      return response.data;
    },
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['wallet'] });
      queryClient.invalidateQueries({ queryKey: ['positions'] });
      queryClient.invalidateQueries({ queryKey: ['transactions'] });
      notificationService.success(data.message);
      setShowTradeModal(false);
      resetForm();
    },
    onError: (error: any) => {
      notificationService.error(error.response?.data?.detail || 'Trade failed');
    },
  });

  // Deposit mutation
  const depositMutation = useMutation({
    mutationFn: async (amount: number) => {
      const response = await apiClient.instance.post('/wallet/deposit', {
        amount: amount,
      });
      return response.data;
    },
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['wallet'] });
      queryClient.invalidateQueries({ queryKey: ['transactions'] });
      notificationService.success(`Successfully deposited $${parseFloat(depositAmount).toLocaleString()}`);
      setShowDepositModal(false);
      setDepositAmount('');
    },
    onError: (error: any) => {
      notificationService.error(error.response?.data?.detail || 'Deposit failed');
    },
  });

  const resetForm = () => {
    setSelectedStock(null);
    setShares('');
  };

  // For the SELL flow we resolve the active position so we can cap shares
  // at the holding and show the "ALL" shortcut. For BUY there is no
  // position yet so this is null.
  const selectedPosition =
    selectedStock && tradeMode === 'sell'
      ? (positions ?? []).find((p) => p.stockSymbol === selectedStock.symbol) ?? null
      : null;

  // Current price for the Estimated Total preview. Sell uses the position
  // row (already fetched with the positions list), buy hits a dedicated
  // /stocks/{symbol}/price query that only runs while the modal is open.
  const livePrice: number | null =
    tradeMode === 'sell'
      ? selectedPosition?.currentPrice ?? null
      : (buyPriceQuery.data ?? null);

  const sharesNum = parseFloat(shares);
  const validShares = !isNaN(sharesNum) && sharesNum > 0;
  const estimatedTotal = validShares && livePrice != null ? sharesNum * livePrice : null;

  // Hard caps for the shares input.
  const exceedsHolding =
    tradeMode === 'sell' && selectedPosition != null && validShares && sharesNum > selectedPosition.shares;
  const insufficientBalance =
    tradeMode === 'buy' &&
    estimatedTotal != null &&
    wallet != null &&
    estimatedTotal > wallet.balance;

  const submitDisabled =
    !selectedStock ||
    !shares ||
    !validShares ||
    exceedsHolding ||
    insufficientBalance ||
    buyMutation.isPending ||
    sellMutation.isPending;

  const handleDeposit = () => {
    const amount = parseFloat(depositAmount);
    if (isNaN(amount) || amount <= 0) {
      notificationService.error('Please enter a valid amount');
      return;
    }
    if (!wallet?.isAdmin && wallet?.weeklyDepositRemaining !== null && wallet?.weeklyDepositRemaining !== undefined && amount > wallet.weeklyDepositRemaining) {
      notificationService.error(`Amount exceeds your weekly limit. Max: $${wallet.weeklyDepositRemaining.toLocaleString()}`);
      return;
    }
    depositMutation.mutate(amount);
  };

  const handleTrade = () => {
    if (!selectedStock || !shares) {
      notificationService.error('Please select a stock and enter shares');
      return;
    }
    if (!validShares) {
      notificationService.error('Please enter a valid number of shares');
      return;
    }
    if (exceedsHolding && selectedPosition) {
      notificationService.error(
        `You only hold ${selectedPosition.shares} shares of ${selectedPosition.stockSymbol}.`,
      );
      return;
    }
    if (insufficientBalance && wallet) {
      notificationService.error(
        `Estimated cost exceeds your balance of ${formatCurrency(wallet.balance)}.`,
      );
      return;
    }

    if (tradeMode === 'buy') {
      buyMutation.mutate({ stockSymbol: selectedStock.symbol, shares: sharesNum });
    } else {
      sellMutation.mutate({ stockSymbol: selectedStock.symbol, shares: sharesNum });
    }
  };

  const formatCurrency = (value: number) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD',
    }).format(value);
  };

  const getTransactionIcon = (type: string) => {
    switch (type) {
      case 'deposit': return '💵';
      case 'withdrawal': return '💸';
      case 'buy': return '📈';
      case 'sell': return '📉';
      default: return '💰';
    }
  };

  const getTransactionColor = (type: string) => {
    switch (type) {
      case 'deposit':
      case 'sell':
        return 'text-emerald-400';
      case 'withdrawal':
      case 'buy':
        return 'text-red-400';
      default:
        return 'text-white';
    }
  };

  return (
    <MainLayout>
      <div className="min-h-screen bg-gradient-to-b from-slate-900 via-slate-900 to-slate-800 py-8">
        <div className="max-w-6xl mx-auto px-4">
          {/* Header */}
          <div className="flex items-center justify-between mb-8">
            <div>
              <h1 className="text-3xl font-bold text-white">Wallet & Trading</h1>
              <p className="text-slate-400 mt-1">Manage your virtual portfolio</p>
            </div>
            <Button onClick={() => setShowTradeModal(true)} variant="primary" size="lg">
              🔄 New Trade
            </Button>
          </div>

          {/* Balance Card */}
          <div className="bg-gradient-to-r from-emerald-600 to-teal-600 rounded-2xl p-8 mb-8">
            <div className="flex items-start justify-between">
              <div>
                <p className="text-white/80 text-sm mb-2">Available Balance</p>
                {walletLoading ? (
                  <Skeleton className="h-12 w-48 bg-white/20" />
                ) : (
                  <p className="text-5xl font-bold text-white font-mono">
                    {formatCurrency(wallet?.balance || 0)}
                  </p>
                )}
              </div>
              {wallet?.isAdmin && (
                <span className="px-3 py-1 bg-amber-500 text-white text-sm font-semibold rounded-full">
                  Admin
                </span>
              )}
            </div>
            <div className="flex gap-4 mt-6">
              <Button
                onClick={() => setShowDepositModal(true)}
                variant="secondary"
                className="bg-white/20 hover:bg-white/30 text-white border-white/30"
              >
                💵 Deposit
              </Button>
              <Button
                onClick={() => {
                  setTradeMode('buy');
                  setShowTradeModal(true);
                }}
                variant="secondary"
                className="bg-white/20 hover:bg-white/30 text-white border-white/30"
              >
                📈 Buy Stock
              </Button>
              <Button
                onClick={() => {
                  setTradeMode('sell');
                  setShowTradeModal(true);
                }}
                variant="secondary"
                className="bg-white/20 hover:bg-white/30 text-white border-white/30"
              >
                📉 Sell Stock
              </Button>
            </div>
          </div>

          {/* Stats */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
            <div className="bg-slate-800/50 rounded-xl p-4 border border-slate-700/50">
              <p className="text-slate-400 text-sm">Total Deposited</p>
              <p className="text-xl font-bold text-white font-mono">
                {formatCurrency(wallet?.totalDeposited || 0)}
              </p>
            </div>
            {!wallet?.isAdmin && (
              <div className="bg-slate-800/50 rounded-xl p-4 border border-slate-700/50">
                <p className="text-slate-400 text-sm">Weekly Limit Remaining</p>
                <p className="text-xl font-bold text-emerald-400 font-mono">
                  {wallet?.weeklyDepositRemaining !== null && wallet?.weeklyDepositRemaining !== undefined
                    ? formatCurrency(wallet.weeklyDepositRemaining)
                    : 'Unlimited'}
                </p>
                <p className="text-xs text-slate-500 mt-1">
                  Used: {formatCurrency(wallet?.weeklyDepositUsed || 0)} / $10,000
                </p>
              </div>
            )}
            {wallet?.isAdmin && (
              <div className="bg-slate-800/50 rounded-xl p-4 border border-amber-500/30">
                <p className="text-slate-400 text-sm">Deposit Limit</p>
                <p className="text-xl font-bold text-amber-400">Unlimited</p>
                <p className="text-xs text-slate-500 mt-1">Admin privileges</p>
              </div>
            )}
            <div className="bg-slate-800/50 rounded-xl p-4 border border-slate-700/50">
              <p className="text-slate-400 text-sm">Trades Today</p>
              <p className="text-xl font-bold text-white">
                {transactions?.filter(t => {
                  const today = new Date().toDateString();
                  return new Date(t.createdAt).toDateString() === today && ['buy', 'sell'].includes(t.transactionType);
                }).length || 0}
              </p>
            </div>
            <div className="bg-slate-800/50 rounded-xl p-4 border border-slate-700/50">
              <p className="text-slate-400 text-sm">Total Transactions</p>
              <p className="text-xl font-bold text-white">{transactions?.length || 0}</p>
            </div>
          </div>

          {/* Portfolio Performance — live P/L across all open positions */}
          <div className="bg-slate-800/50 rounded-xl border border-slate-700/50 p-6 mb-8">
            <div className="flex items-baseline justify-between mb-4">
              <h2 className="text-xl font-semibold text-white">Portfolio Performance</h2>
              <span className="text-xs text-slate-500">Live · refreshes every 15s</span>
            </div>
            {portfolio ? (
              <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
                <div className="bg-slate-700/30 rounded-lg p-4">
                  <p className="text-slate-400 text-xs uppercase">Total Value</p>
                  <p className="text-2xl font-bold text-white font-mono">
                    {formatCurrency(portfolio.totalValue)}
                  </p>
                  <p className="text-xs text-slate-500 mt-1">
                    Cash {formatCurrency(portfolio.cashBalance)} · Positions{' '}
                    {formatCurrency(portfolio.positionsValue)}
                  </p>
                </div>
                <div className="bg-slate-700/30 rounded-lg p-4">
                  <p className="text-slate-400 text-xs uppercase">Unrealized P/L</p>
                  <p
                    className={`text-2xl font-bold font-mono ${
                      portfolio.totalPnl >= 0 ? 'text-emerald-400' : 'text-red-400'
                    }`}
                  >
                    {portfolio.totalPnl >= 0 ? '+' : ''}
                    {formatCurrency(portfolio.totalPnl)}
                  </p>
                  <p
                    className={`text-xs mt-1 ${
                      portfolio.totalPnlPercent >= 0 ? 'text-emerald-400/80' : 'text-red-400/80'
                    }`}
                  >
                    {portfolio.totalPnlPercent >= 0 ? '+' : ''}
                    {portfolio.totalPnlPercent.toFixed(2)}%
                  </p>
                </div>
                <div className="bg-slate-700/30 rounded-lg p-4">
                  <p className="text-slate-400 text-xs uppercase">Today</p>
                  <p
                    className={`text-2xl font-bold font-mono ${
                      portfolio.dailyPnl >= 0 ? 'text-emerald-400' : 'text-red-400'
                    }`}
                  >
                    {portfolio.dailyPnl >= 0 ? '+' : ''}
                    {formatCurrency(portfolio.dailyPnl)}
                  </p>
                  <p
                    className={`text-xs mt-1 ${
                      portfolio.dailyPnlPercent >= 0 ? 'text-emerald-400/80' : 'text-red-400/80'
                    }`}
                  >
                    {portfolio.dailyPnlPercent >= 0 ? '+' : ''}
                    {portfolio.dailyPnlPercent.toFixed(2)}%
                  </p>
                </div>
                <div className="bg-slate-700/30 rounded-lg p-4">
                  <p className="text-slate-400 text-xs uppercase">Positions</p>
                  <p className="text-2xl font-bold text-white font-mono">
                    {portfolio.positionsCount}
                  </p>
                  <p className="text-xs text-slate-500 mt-1">
                    <span className="text-emerald-400">{portfolio.winningPositions}↑</span>{' '}
                    <span className="text-red-400">{portfolio.losingPositions}↓</span>
                  </p>
                </div>
                <div className="bg-slate-700/30 rounded-lg p-4">
                  <p className="text-slate-400 text-xs uppercase">Cash Ratio</p>
                  <p className="text-2xl font-bold text-white font-mono">
                    {portfolio.totalValue > 0
                      ? ((portfolio.cashBalance / portfolio.totalValue) * 100).toFixed(0)
                      : '0'}
                    %
                  </p>
                  <p className="text-xs text-slate-500 mt-1">of total value</p>
                </div>
              </div>
            ) : (
              <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
                {[1, 2, 3, 4, 5].map((i) => (
                  <Skeleton key={i} className="h-24 w-full bg-slate-700" />
                ))}
              </div>
            )}
          </div>

          {/* My Positions — per-stock P/L */}
          <div className="bg-slate-800/50 rounded-xl border border-slate-700/50 overflow-hidden mb-8">
            <div className="p-6 border-b border-slate-700/50 flex items-baseline justify-between">
              <h2 className="text-xl font-semibold text-white">My Positions</h2>
              <span className="text-xs text-slate-500">
                {positions?.length ? `${positions.length} open` : ''}
              </span>
            </div>
            {positions && positions.length > 0 ? (
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead className="bg-slate-700/30 text-slate-300">
                    <tr>
                      <th className="px-4 py-3 text-left">Symbol</th>
                      <th className="px-4 py-3 text-right">Shares</th>
                      <th className="px-4 py-3 text-right">Avg Cost</th>
                      <th className="px-4 py-3 text-right">Current Price</th>
                      <th className="px-4 py-3 text-right">Market Value</th>
                      <th className="px-4 py-3 text-right">P/L</th>
                      <th className="px-4 py-3 text-right">%</th>
                    </tr>
                  </thead>
                  <tbody>
                    {positions.map((pos) => {
                      const pnl = pos.unrealizedPnl ?? 0;
                      const pnlPct = pos.unrealizedPnlPercent ?? 0;
                      const tone = pnl >= 0 ? 'text-emerald-400' : 'text-red-400';
                      return (
                        <tr
                          key={pos.id}
                          className="border-t border-slate-700/40 hover:bg-slate-700/20 cursor-pointer transition-colors"
                          onClick={() => router.push(`/stocks/${pos.stockSymbol}`)}
                        >
                          <td className="px-4 py-3">
                            <div className="font-semibold text-indigo-400">{pos.stockSymbol}</div>
                            <div className="text-xs text-slate-500">{pos.stockName}</div>
                          </td>
                          <td className="px-4 py-3 text-right text-white font-mono">
                            {pos.shares.toLocaleString()}
                          </td>
                          <td className="px-4 py-3 text-right text-slate-300 font-mono">
                            {formatCurrency(pos.averageCost)}
                          </td>
                          <td className="px-4 py-3 text-right text-slate-200 font-mono">
                            {pos.currentPrice != null ? formatCurrency(pos.currentPrice) : '—'}
                          </td>
                          <td className="px-4 py-3 text-right text-white font-mono">
                            {pos.currentValue != null ? formatCurrency(pos.currentValue) : '—'}
                          </td>
                          <td className={`px-4 py-3 text-right font-mono font-semibold ${tone}`}>
                            {pos.unrealizedPnl != null
                              ? `${pnl >= 0 ? '+' : ''}${formatCurrency(pnl)}`
                              : '—'}
                          </td>
                          <td className={`px-4 py-3 text-right font-mono ${tone}`}>
                            {pos.unrealizedPnlPercent != null
                              ? `${pnlPct >= 0 ? '+' : ''}${pnlPct.toFixed(2)}%`
                              : '—'}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="p-12 text-center">
                <p className="text-slate-400">No open positions yet.</p>
                <p className="text-xs text-slate-500 mt-2">
                  Buy a stock to start building your portfolio.
                </p>
              </div>
            )}
          </div>

          {/* Transaction History */}
          <div className="bg-slate-800/50 rounded-xl border border-slate-700/50 overflow-hidden">
            <div className="p-6 border-b border-slate-700/50">
              <h2 className="text-xl font-semibold text-white">Transaction History</h2>
            </div>
            
            {txLoading ? (
              <div className="p-6 space-y-4">
                {[1, 2, 3, 4, 5].map((i) => (
                  <Skeleton key={i} className="h-16 w-full bg-slate-700" />
                ))}
              </div>
            ) : transactions && transactions.length > 0 ? (
              <div className="divide-y divide-slate-700/50 max-h-[500px] overflow-y-auto">
                {transactions.map((tx) => (
                  <div key={tx.id} className="p-4 hover:bg-slate-700/20 transition-colors">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-4">
                        <span className="text-2xl">{getTransactionIcon(tx.transactionType)}</span>
                        <div>
                          <p className="font-medium text-white capitalize">
                            {tx.transactionType}
                            {tx.stockSymbol && (
                              <span className="ml-2 text-indigo-400">{tx.stockSymbol}</span>
                            )}
                          </p>
                          <p className="text-sm text-slate-400">
                            {tx.shares && `${tx.shares} shares`}
                            {tx.pricePerShare && ` @ ${formatCurrency(tx.pricePerShare)}`}
                          </p>
                          <p className="text-xs text-slate-500">
                            {new Date(tx.createdAt).toLocaleString()}
                          </p>
                        </div>
                      </div>
                      <div className="text-right">
                        <p className={`text-lg font-mono font-semibold ${getTransactionColor(tx.transactionType)}`}>
                          {tx.transactionType === 'buy' || tx.transactionType === 'withdrawal' ? '-' : '+'}
                          {formatCurrency(tx.amount)}
                        </p>
                        <span className={`text-xs px-2 py-0.5 rounded-full ${
                          tx.status === 'completed' ? 'bg-emerald-500/20 text-emerald-400' : 'bg-amber-500/20 text-amber-400'
                        }`}>
                          {tx.status}
                        </span>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="p-12 text-center">
                <div className="text-5xl mb-4">📜</div>
                <p className="text-slate-400">No transactions yet</p>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Trade Modal */}
      {showTradeModal && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50">
          <div className="bg-slate-800 rounded-2xl p-8 max-w-lg w-full mx-4 border border-slate-700">
            <h2 className="text-2xl font-bold text-white mb-6">
              {tradeMode === 'buy' ? '📈 Buy Stock' : '📉 Sell Stock'}
            </h2>

            {/* Mode Toggle */}
            <div className="flex gap-2 mb-6">
              <button
                onClick={() => setTradeMode('buy')}
                className={`flex-1 py-2 rounded-lg font-medium transition-colors ${
                  tradeMode === 'buy'
                    ? 'bg-emerald-500 text-white'
                    : 'bg-slate-700 text-slate-400 hover:bg-slate-600'
                }`}
              >
                Buy
              </button>
              <button
                onClick={() => setTradeMode('sell')}
                className={`flex-1 py-2 rounded-lg font-medium transition-colors ${
                  tradeMode === 'sell'
                    ? 'bg-red-500 text-white'
                    : 'bg-slate-700 text-slate-400 hover:bg-slate-600'
                }`}
              >
                Sell
              </button>
            </div>

            {/* Stock Selection */}
            <div className="mb-4">
              <label className="block text-sm text-slate-400 mb-2">Select Stock</label>
              {tradeMode === 'buy' ? (
                <StockSearchAutocomplete
                  onSelect={(stock) => {
                    setSelectedStock(stock);
                    setShares('');
                  }}
                  placeholder="Search for a stock..."
                />
              ) : (
                <select
                  value={selectedStock?.symbol || ''}
                  onChange={(e) => {
                    const pos = (positions ?? []).find((p) => p.stockSymbol === e.target.value);
                    if (pos) {
                      setSelectedStock({ symbol: pos.stockSymbol, name: pos.stockName });
                      setShares('');
                    } else {
                      setSelectedStock(null);
                    }
                  }}
                  className="w-full bg-slate-900 border border-slate-700 rounded-lg px-4 py-3 text-white focus:outline-none focus:border-indigo-500"
                >
                  <option value="">
                    {positions && positions.length === 0
                      ? 'No positions to sell'
                      : 'Select a position to sell'}
                  </option>
                  {(positions ?? []).map((pos) => (
                    <option key={pos.id} value={pos.stockSymbol}>
                      {pos.stockSymbol} — {pos.shares} shares
                    </option>
                  ))}
                </select>
              )}
            </div>

            {selectedStock && (
              <div className="bg-slate-700/50 rounded-lg p-4 mb-4 flex items-baseline justify-between">
                <div>
                  <p className="font-semibold text-white">{selectedStock.symbol}</p>
                  <p className="text-sm text-slate-400">{selectedStock.name}</p>
                </div>
                <div className="text-right">
                  <p className="text-xs text-slate-500">Current price</p>
                  <p className="text-sm font-mono text-white">
                    {livePrice != null
                      ? formatCurrency(livePrice)
                      : tradeMode === 'buy' && buyPriceQuery.isLoading
                        ? '…'
                        : '—'}
                  </p>
                </div>
              </div>
            )}

            {/* Shares Input */}
            <div className="mb-4">
              <div className="flex items-center justify-between mb-2">
                <label className="block text-sm text-slate-400">Number of Shares</label>
                {tradeMode === 'sell' && selectedPosition && (
                  <button
                    type="button"
                    onClick={() => setShares(String(selectedPosition.shares))}
                    className="text-xs text-indigo-400 hover:text-indigo-300 font-semibold"
                  >
                    ALL ({selectedPosition.shares})
                  </button>
                )}
              </div>
              <input
                type="number"
                min={0}
                step={tradeMode === 'sell' ? 1 : 0.01}
                max={tradeMode === 'sell' && selectedPosition ? selectedPosition.shares : undefined}
                value={shares}
                disabled={!selectedStock}
                onChange={(e) => {
                  const raw = e.target.value;
                  if (raw === '') {
                    setShares('');
                    return;
                  }
                  const n = parseFloat(raw);
                  if (
                    tradeMode === 'sell' &&
                    selectedPosition &&
                    !isNaN(n) &&
                    n > selectedPosition.shares
                  ) {
                    setShares(String(selectedPosition.shares));
                    return;
                  }
                  setShares(raw);
                }}
                placeholder={selectedStock ? '0' : 'Select a stock first'}
                className={`w-full rounded-lg px-4 py-3 text-xl font-mono focus:outline-none border ${
                  selectedStock
                    ? 'bg-slate-900 border-slate-700 text-white focus:border-indigo-500'
                    : 'bg-slate-900/40 border-slate-800 text-slate-500 cursor-not-allowed'
                }`}
              />
            </div>

            {/* Estimated total + after-trade preview */}
            <div className="bg-slate-700/30 rounded-lg p-4 mb-4 space-y-2 text-sm">
              <div className="flex justify-between">
                <span className="text-slate-400">Available balance</span>
                <span className="font-mono text-white">
                  {formatCurrency(wallet?.balance || 0)}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">Estimated total</span>
                <span className="font-mono text-white">
                  {estimatedTotal != null ? formatCurrency(estimatedTotal) : '—'}
                </span>
              </div>
              {tradeMode === 'buy' && estimatedTotal != null && wallet && (
                <div className="flex justify-between">
                  <span className="text-slate-400">After purchase balance</span>
                  <span
                    className={`font-mono ${
                      insufficientBalance ? 'text-red-400' : 'text-emerald-400'
                    }`}
                  >
                    {formatCurrency(wallet.balance - estimatedTotal)}
                  </span>
                </div>
              )}
              {tradeMode === 'sell' && estimatedTotal != null && wallet && selectedPosition && (
                <>
                  <div className="flex justify-between">
                    <span className="text-slate-400">After sale balance</span>
                    <span className="font-mono text-emerald-400">
                      {formatCurrency(wallet.balance + estimatedTotal)}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-400">Remaining shares</span>
                    <span className="font-mono text-white">
                      {Math.max(0, selectedPosition.shares - sharesNum)} of{' '}
                      {selectedPosition.shares}
                    </span>
                  </div>
                </>
              )}
              {insufficientBalance && (
                <p className="text-xs text-red-400 mt-1">
                  Estimated cost exceeds your available balance.
                </p>
              )}
              {exceedsHolding && selectedPosition && (
                <p className="text-xs text-red-400 mt-1">
                  You only hold {selectedPosition.shares} shares of {selectedPosition.stockSymbol}.
                </p>
              )}
            </div>

            {/* Action Buttons */}
            <div className="flex gap-3">
              <Button
                onClick={handleTrade}
                variant="primary"
                className={`flex-1 ${tradeMode === 'sell' ? 'bg-red-500 hover:bg-red-600' : ''}`}
                disabled={submitDisabled}
              >
                {(buyMutation.isPending || sellMutation.isPending)
                  ? 'Processing...'
                  : tradeMode === 'buy'
                    ? 'Buy Now'
                    : 'Sell Now'}
              </Button>
              <Button
                onClick={() => {
                  setShowTradeModal(false);
                  resetForm();
                }}
                variant="secondary"
                className="flex-1"
              >
                Cancel
              </Button>
            </div>
          </div>
        </div>
      )}

      {/* Deposit Modal */}
      {showDepositModal && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50">
          <div className="bg-slate-800 rounded-2xl p-8 max-w-lg w-full mx-4 border border-slate-700">
            <h2 className="text-2xl font-bold text-white mb-6">💵 Deposit Funds</h2>

            {/* Current Balance */}
            <div className="bg-slate-700/50 rounded-lg p-4 mb-6">
              <p className="text-slate-400 text-sm">Current Balance</p>
              <p className="text-2xl font-bold text-white font-mono">
                {formatCurrency(wallet?.balance || 0)}
              </p>
            </div>

            {/* Weekly Limit Info (for non-admins) */}
            {!wallet?.isAdmin && (
              <div className="bg-indigo-500/20 border border-indigo-500/30 rounded-lg p-4 mb-6">
                <p className="text-indigo-300 text-sm font-medium mb-2">Weekly Deposit Limit</p>
                <div className="flex justify-between text-sm">
                  <span className="text-slate-300">Used this week:</span>
                  <span className="text-white font-mono">{formatCurrency(wallet?.weeklyDepositUsed || 0)}</span>
                </div>
                <div className="flex justify-between text-sm mt-1">
                  <span className="text-slate-300">Remaining:</span>
                  <span className="text-emerald-400 font-mono font-semibold">
                    {wallet?.weeklyDepositRemaining !== null && wallet?.weeklyDepositRemaining !== undefined
                      ? formatCurrency(wallet.weeklyDepositRemaining)
                      : formatCurrency(0)}
                  </span>
                </div>
                <div className="w-full bg-slate-700 rounded-full h-2 mt-3">
                  <div
                    className="bg-indigo-500 rounded-full h-2 transition-all"
                    style={{ width: `${((wallet?.weeklyDepositUsed || 0) / 10000) * 100}%` }}
                  />
                </div>
                <p className="text-xs text-slate-400 mt-2">
                  Limit resets every 7 days
                </p>
              </div>
            )}

            {/* Admin Badge */}
            {wallet?.isAdmin && (
              <div className="bg-amber-500/20 border border-amber-500/30 rounded-lg p-4 mb-6">
                <div className="flex items-center gap-2">
                  <span className="text-xl">👑</span>
                  <div>
                    <p className="text-amber-300 font-semibold">Admin Privileges</p>
                    <p className="text-amber-300/80 text-sm">No deposit limits apply to your account</p>
                  </div>
                </div>
              </div>
            )}

            {/* Amount Input */}
            <div className="mb-6">
              <label className="block text-sm text-slate-400 mb-2">Amount to Deposit</label>
              <div className="relative">
                <span className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400 text-xl">$</span>
                <input
                  type="number"
                  value={depositAmount}
                  onChange={(e) => setDepositAmount(e.target.value)}
                  placeholder={wallet?.isAdmin ? "1000" : `Max: ${((wallet?.weeklyDepositRemaining !== null && wallet?.weeklyDepositRemaining !== undefined) ? wallet.weeklyDepositRemaining : 0).toLocaleString()}`}
                  className="w-full bg-slate-900 border border-slate-700 rounded-lg pl-10 pr-4 py-3 text-white text-xl font-mono focus:outline-none focus:border-indigo-500"
                />
              </div>
              {!wallet?.isAdmin && wallet?.weeklyDepositRemaining !== null && wallet?.weeklyDepositRemaining !== undefined && parseFloat(depositAmount) > wallet.weeklyDepositRemaining && (
                <p className="text-red-400 text-sm mt-2">
                  Amount exceeds your weekly limit
                </p>
              )}
            </div>

            {/* Quick Amount Buttons */}
            <div className="flex gap-2 mb-6">
              {[100, 500, 1000, 5000].map((amount) => (
                <button
                  key={amount}
                  onClick={() => setDepositAmount(amount.toString())}
                  disabled={!wallet?.isAdmin && wallet?.weeklyDepositRemaining !== null && wallet?.weeklyDepositRemaining !== undefined && amount > wallet.weeklyDepositRemaining}
                  className={`flex-1 py-2 rounded-lg text-sm font-medium transition-colors ${
                    !wallet?.isAdmin && wallet?.weeklyDepositRemaining !== null && wallet?.weeklyDepositRemaining !== undefined && amount > wallet.weeklyDepositRemaining
                      ? 'bg-slate-700/30 text-slate-500 cursor-not-allowed'
                      : 'bg-slate-700 text-white hover:bg-slate-600'
                  }`}
                >
                  ${amount.toLocaleString()}
                </button>
              ))}
            </div>

            {/* Action Buttons */}
            <div className="flex gap-3">
              <Button
                onClick={handleDeposit}
                variant="primary"
                className="flex-1 bg-emerald-600 hover:bg-emerald-700"
                disabled={depositMutation.isPending || !depositAmount || parseFloat(depositAmount) <= 0}
              >
                {depositMutation.isPending ? 'Processing...' : 'Deposit'}
              </Button>
              <Button
                onClick={() => {
                  setShowDepositModal(false);
                  setDepositAmount('');
                }}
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

