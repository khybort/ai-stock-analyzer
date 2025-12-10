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
  });

  // Fetch transactions
  const { data: transactions, isLoading: txLoading } = useQuery<Transaction[]>({
    queryKey: ['transactions'],
    queryFn: async () => {
      const response = await apiClient.instance.get('/wallet/transactions?limit=50');
      return response.data.map(transformTransaction);
    },
  });

  // Fetch positions for selling
  const { data: positions } = useQuery({
    queryKey: ['positions'],
    queryFn: async () => {
      const response = await apiClient.instance.get('/wallet/positions');
      return response.data;
    },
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

    const sharesNum = parseFloat(shares);
    if (isNaN(sharesNum) || sharesNum <= 0) {
      notificationService.error('Please enter a valid number of shares');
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
                  onSelect={(stock) => setSelectedStock(stock)}
                  placeholder="Search for a stock..."
                />
              ) : (
                <select
                  value={selectedStock?.symbol || ''}
                  onChange={(e) => {
                    const pos = positions?.find((p: any) => p.stock_symbol === e.target.value);
                    if (pos) {
                      setSelectedStock({ symbol: pos.stock_symbol, name: pos.stock_name });
                    }
                  }}
                  className="w-full bg-slate-900 border border-slate-700 rounded-lg px-4 py-3 text-white focus:outline-none focus:border-indigo-500"
                >
                  <option value="">Select a position to sell</option>
                  {positions?.map((pos: any) => (
                    <option key={pos.id} value={pos.stock_symbol}>
                      {pos.stock_symbol} - {pos.shares} shares
                    </option>
                  ))}
                </select>
              )}
            </div>

            {selectedStock && (
              <div className="bg-slate-700/50 rounded-lg p-4 mb-4">
                <p className="font-semibold text-white">{selectedStock.symbol}</p>
                <p className="text-sm text-slate-400">{selectedStock.name}</p>
              </div>
            )}

            {/* Shares Input */}
            <div className="mb-6">
              <label className="block text-sm text-slate-400 mb-2">Number of Shares</label>
              <input
                type="number"
                value={shares}
                onChange={(e) => setShares(e.target.value)}
                placeholder="100"
                className="w-full bg-slate-900 border border-slate-700 rounded-lg px-4 py-3 text-white text-xl font-mono focus:outline-none focus:border-indigo-500"
              />
            </div>

            {/* Available Balance */}
            <div className="bg-slate-700/30 rounded-lg p-3 mb-6">
              <p className="text-sm text-slate-400">Available Balance</p>
              <p className="text-lg font-mono text-white">{formatCurrency(wallet?.balance || 0)}</p>
            </div>

            {/* Action Buttons */}
            <div className="flex gap-3">
              <Button
                onClick={handleTrade}
                variant="primary"
                className={`flex-1 ${tradeMode === 'sell' ? 'bg-red-500 hover:bg-red-600' : ''}`}
                disabled={buyMutation.isPending || sellMutation.isPending}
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

