/**
 * Trading Signals Page - Strong Buy/Sell Recommendations
 */
import { useRouter } from 'next/router';
import MainLayout from '@/presentation/layouts/MainLayout';
import { useAuth } from '@/presentation/hooks/useAuth';
import { useQuery } from '@tanstack/react-query';
import { ApiClient } from '@/infrastructure/clients/ApiClient';
import { AuthService } from '@/infrastructure/services/AuthService';
import Button from '@/presentation/components/common/Button';
import { Skeleton } from '@/presentation/components/common/Skeleton';

const authService = new AuthService();
const apiClient = new ApiClient(process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000', authService);

interface Signal {
  id: number;
  stockId: number;
  stockSymbol: string;
  stockName?: string;
  signalType: string;
  strength: number;
  confidence: number;
  reasoning: string;
  priceTarget?: number;
  currentPrice?: number;
  potentialReturn?: number;
  riskLevel: string;
  timeHorizon: string;
  createdAt: string;
}

function transformSignal(data: any): Signal {
  return {
    id: data.id,
    stockId: data.stock_id,
    stockSymbol: data.stock_symbol,
    stockName: data.stock_name,
    signalType: data.signal_type,
    strength: data.strength,
    confidence: parseFloat(data.confidence),
    reasoning: data.reasoning,
    priceTarget: data.price_target ? parseFloat(data.price_target) : undefined,
    currentPrice: data.current_price ? parseFloat(data.current_price) : undefined,
    potentialReturn: data.potential_return ? parseFloat(data.potential_return) : undefined,
    riskLevel: data.risk_level,
    timeHorizon: data.time_horizon,
    createdAt: data.created_at,
  };
}

export default function SignalsPage() {
  useAuth('/login');
  const router = useRouter();

  // Fetch all signals
  const { data: signalsData, isLoading } = useQuery({
    queryKey: ['signals'],
    queryFn: async () => {
      const response = await apiClient.instance.get('/portfolios/signals?limit=30');
      return {
        strongSignals: response.data.strong_signals.map(transformSignal),
        recentSignals: response.data.recent_signals.map(transformSignal),
        totalSignals: response.data.total_signals,
      };
    },
    refetchInterval: 60000, // Refresh every minute
  });

  // Fetch urgent signals
  const { data: urgentSignals } = useQuery({
    queryKey: ['signals', 'urgent'],
    queryFn: async () => {
      const response = await apiClient.instance.get('/portfolios/signals/urgent');
      return response.data.map(transformSignal);
    },
    refetchInterval: 30000, // Refresh every 30 seconds
  });

  const formatCurrency = (value: number) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD',
    }).format(value);
  };

  const getSignalColor = (type: string) => {
    switch (type) {
      case 'strong_buy': return 'from-emerald-500 to-green-600';
      case 'buy': return 'from-emerald-400 to-emerald-500';
      case 'hold': return 'from-amber-400 to-orange-500';
      case 'sell': return 'from-red-400 to-red-500';
      case 'strong_sell': return 'from-red-500 to-red-700';
      default: return 'from-slate-500 to-slate-600';
    }
  };

  const getSignalIcon = (type: string) => {
    switch (type) {
      case 'strong_buy': return '🚀';
      case 'buy': return '📈';
      case 'hold': return '⏸️';
      case 'sell': return '📉';
      case 'strong_sell': return '🔻';
      default: return '📊';
    }
  };

  const getRiskColor = (risk: string) => {
    switch (risk) {
      case 'low': return 'text-emerald-400';
      case 'medium': return 'text-amber-400';
      case 'high': return 'text-red-400';
      default: return 'text-slate-400';
    }
  };

  const SignalCard = ({ signal, featured = false }: { signal: Signal; featured?: boolean }) => (
    <div
      className={`bg-slate-800/50 rounded-xl border border-slate-700/50 overflow-hidden hover:border-slate-600 transition-all cursor-pointer ${
        featured ? 'ring-2 ring-amber-500/50' : ''
      }`}
      onClick={() => router.push(`/stocks/${signal.stockSymbol}`)}
    >
      {/* Signal Header */}
      <div className={`bg-gradient-to-r ${getSignalColor(signal.signalType)} p-4`}>
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <span className="text-3xl">{getSignalIcon(signal.signalType)}</span>
            <div>
              <p className="text-white font-bold text-xl">{signal.stockSymbol}</p>
              <p className="text-white/80 text-sm">{signal.stockName}</p>
            </div>
          </div>
          <div className="text-right">
            <p className="text-white font-bold text-2xl">{signal.strength}/10</p>
            <p className="text-white/80 text-xs">Strength</p>
          </div>
        </div>
      </div>

      {/* Signal Body */}
      <div className="p-4">
        {/* Price Info */}
        {signal.currentPrice && (
          <div className="flex items-center justify-between mb-4">
            <div>
              <p className="text-slate-400 text-xs">Current Price</p>
              <p className="text-white font-mono text-lg">{formatCurrency(signal.currentPrice)}</p>
            </div>
            {signal.potentialReturn && (
              <div className="text-right">
                <p className="text-slate-400 text-xs">Potential Return</p>
                <p className={`font-bold text-lg ${signal.potentialReturn >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
                  {signal.potentialReturn >= 0 ? '+' : ''}{signal.potentialReturn.toFixed(1)}%
                </p>
              </div>
            )}
          </div>
        )}

        {/* Confidence Bar */}
        <div className="mb-4">
          <div className="flex justify-between text-sm mb-1">
            <span className="text-slate-400">Confidence</span>
            <span className="text-white">{(signal.confidence * 100).toFixed(0)}%</span>
          </div>
          <div className="w-full bg-slate-700 rounded-full h-2">
            <div
              className="bg-indigo-500 rounded-full h-2 transition-all"
              style={{ width: `${signal.confidence * 100}%` }}
            />
          </div>
        </div>

        {/* Reasoning */}
        <p className="text-slate-300 text-sm mb-4 line-clamp-2">{signal.reasoning}</p>

        {/* Meta Info */}
        <div className="flex items-center justify-between text-xs">
          <div className="flex gap-3">
            <span className={`px-2 py-1 rounded-full bg-slate-700 ${getRiskColor(signal.riskLevel)}`}>
              {signal.riskLevel} risk
            </span>
            <span className="px-2 py-1 rounded-full bg-slate-700 text-slate-300">
              {signal.timeHorizon} term
            </span>
          </div>
          <span className="text-slate-500">
            {new Date(signal.createdAt).toLocaleDateString()}
          </span>
        </div>
      </div>
    </div>
  );

  return (
    <MainLayout>
      <div className="min-h-screen bg-gradient-to-b from-slate-900 via-slate-900 to-slate-800 py-8">
        <div className="max-w-7xl mx-auto px-4">
          {/* Header */}
          <div className="mb-8">
            <h1 className="text-3xl font-bold text-white">🚨 Trading Signals</h1>
            <p className="text-slate-400 mt-1">AI-generated buy/sell recommendations based on real analysis</p>
          </div>

          {/* Urgent Signals Banner */}
          {urgentSignals && urgentSignals.length > 0 && (
            <div className="bg-gradient-to-r from-amber-500/20 to-orange-500/20 border border-amber-500/50 rounded-xl p-6 mb-8">
              <div className="flex items-center gap-3 mb-4">
                <span className="text-2xl animate-pulse">🔔</span>
                <h2 className="text-xl font-bold text-white">Urgent Signals</h2>
                <span className="px-2 py-0.5 bg-amber-500 text-white text-xs rounded-full animate-pulse">
                  {urgentSignals.length} new
                </span>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {urgentSignals.slice(0, 3).map((signal) => (
                  <SignalCard key={signal.id} signal={signal} featured />
                ))}
              </div>
            </div>
          )}

          {/* Strong Signals */}
          {isLoading ? (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 mb-8">
              {[1, 2, 3].map((i) => (
                <Skeleton key={i} className="h-64 w-full bg-slate-800" />
              ))}
            </div>
          ) : signalsData?.strongSignals && signalsData.strongSignals.length > 0 && (
            <div className="mb-8">
              <h2 className="text-xl font-semibold text-white mb-4 flex items-center gap-2">
                💪 Strong Signals
              </h2>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                {signalsData.strongSignals.map((signal) => (
                  <SignalCard key={signal.id} signal={signal} />
                ))}
              </div>
            </div>
          )}

          {/* All Signals */}
          <div>
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-xl font-semibold text-white flex items-center gap-2">
                📊 All Signals
                {signalsData && (
                  <span className="text-sm text-slate-400 font-normal">
                    ({signalsData.totalSignals} total)
                  </span>
                )}
              </h2>
            </div>
            
            {isLoading ? (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                {[1, 2, 3, 4, 5, 6].map((i) => (
                  <Skeleton key={i} className="h-64 w-full bg-slate-800" />
                ))}
              </div>
            ) : signalsData?.recentSignals && signalsData.recentSignals.length > 0 ? (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                {signalsData.recentSignals.map((signal) => (
                  <SignalCard key={signal.id} signal={signal} />
                ))}
              </div>
            ) : (
              <div className="bg-slate-800/50 rounded-xl p-12 text-center border border-slate-700/50">
                <div className="text-5xl mb-4">📊</div>
                <p className="text-slate-400 mb-4">No trading signals yet</p>
                <p className="text-slate-500 text-sm mb-6">
                  Run AI analyses on stocks to generate trading signals
                </p>
                <Button onClick={() => router.push('/stocks')} variant="primary">
                  Search Stocks
                </Button>
              </div>
            )}
          </div>
        </div>
      </div>
    </MainLayout>
  );
}

