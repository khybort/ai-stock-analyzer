/**
 * Professional Stock Detail Page
 * Bloomberg/TradingView style financial data view
 */
import { useEffect, useState, memo, Suspense, useCallback } from 'react';
import { useRouter } from 'next/router';
import dynamic from 'next/dynamic';
import MainLayout from '@/presentation/layouts/MainLayout';
import { useAuth } from '@/presentation/hooks/useAuth';
import { StockRepository } from '@/infrastructure/repositories/StockRepository';
import { ApiClient } from '@/infrastructure/clients/ApiClient';
import { AuthService } from '@/infrastructure/services/AuthService';
import { WebSocketClient } from '@/infrastructure/clients/WebSocketClient';
import { StockDetail } from '@/domain/entities/Stock';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import Button from '@/presentation/components/common/Button';
import { notificationService } from '@/infrastructure/services/NotificationService';
import { WatchlistRepository } from '@/infrastructure/repositories/WatchlistRepository';
import {
  SkeletonChart,
  SkeletonCard,
  Skeleton,
} from '@/presentation/components/common/Skeleton';

// Lazy load chart
const PriceChart = dynamic(() => import('./components/PriceChart'), {
  loading: () => <SkeletonChart height={400} />,
  ssr: false,
});

// Services
const authService = new AuthService();
const apiClient = new ApiClient(
  process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000',
  authService
);
const stockRepository = new StockRepository(apiClient);
const watchlistRepository = new WatchlistRepository(apiClient);

// Time period options
const TIME_PERIODS = [
  { label: '1D', value: '1d', interval: '5m' },
  { label: '5D', value: '5d', interval: '15m' },
  { label: '1M', value: '1mo', interval: '1d' },
  { label: '3M', value: '3mo', interval: '1d' },
  { label: '6M', value: '6mo', interval: '1d' },
  { label: '1Y', value: '1y', interval: '1d' },
] as const;

// Real-time price display with animation
const LivePrice = memo(({ 
  price, 
  previousPrice,
  change,
  changePercent,
  symbol
}: { 
  price: number; 
  previousPrice?: number;
  change?: number;
  changePercent?: number;
  symbol: string;
}) => {
  const isUp = (change || 0) >= 0;
  const flashClass = previousPrice && price !== previousPrice 
    ? price > previousPrice ? 'animate-flash-green' : 'animate-flash-red'
    : '';

  return (
    <div className="flex items-baseline gap-4">
      <span className={`text-5xl font-bold tracking-tight text-white font-mono ${flashClass}`}>
        ${price.toFixed(2)}
      </span>
      <div className="flex flex-col">
        <span className={`text-xl font-semibold ${isUp ? 'text-emerald-400' : 'text-red-400'}`}>
          {isUp ? '+' : ''}{(change || 0).toFixed(2)}
        </span>
        <span className={`text-sm ${isUp ? 'text-emerald-400' : 'text-red-400'}`}>
          ({isUp ? '+' : ''}{(changePercent || 0).toFixed(2)}%)
        </span>
      </div>
    </div>
  );
});
LivePrice.displayName = 'LivePrice';

// Market stats grid
const MarketStats = memo(({ stockDetail }: { stockDetail: StockDetail }) => {
  const stats = [
    { 
      label: 'Open', 
      value: stockDetail.currentPrice?.openPrice,
      format: (v: number) => `$${v.toFixed(2)}`
    },
    { 
      label: 'High', 
      value: stockDetail.currentPrice?.highPrice,
      format: (v: number) => `$${v.toFixed(2)}`,
      color: 'text-emerald-400'
    },
    { 
      label: 'Low', 
      value: stockDetail.currentPrice?.lowPrice,
      format: (v: number) => `$${v.toFixed(2)}`,
      color: 'text-red-400'
    },
    { 
      label: 'Volume', 
      value: stockDetail.currentPrice?.volume,
      format: (v: number) => v >= 1000000 
        ? `${(v / 1000000).toFixed(2)}M` 
        : v >= 1000 
          ? `${(v / 1000).toFixed(1)}K`
          : v.toString()
    },
    { 
      label: 'Market Cap', 
      value: stockDetail.marketData?.marketCap,
      format: (v: number) => v >= 1e12 
        ? `$${(v / 1e12).toFixed(2)}T`
        : v >= 1e9
          ? `$${(v / 1e9).toFixed(2)}B`
          : `$${(v / 1e6).toFixed(2)}M`
    },
    { 
      label: 'P/E Ratio', 
      value: stockDetail.marketData?.peRatio,
      format: (v: number) => v.toFixed(2)
    },
  ];

  return (
    <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
      {stats.map((stat) => (
        <div key={stat.label} className="bg-slate-800/50 rounded-lg p-3">
          <p className="text-xs text-slate-400 uppercase tracking-wide">{stat.label}</p>
          <p className={`text-lg font-mono font-semibold mt-1 ${stat.color || 'text-white'}`}>
            {stat.value ? stat.format(stat.value) : '—'}
          </p>
        </div>
      ))}
    </div>
  );
});
MarketStats.displayName = 'MarketStats';

// Recommendation badge
const RecommendationBadge = memo(({ type, score, confidence }: { 
  type: string; 
  score: number;
  confidence: number;
}) => {
  const colors: Record<string, string> = {
    strong_buy: 'from-emerald-500 to-green-600',
    buy: 'from-emerald-400 to-emerald-500',
    hold: 'from-amber-400 to-orange-500',
    sell: 'from-red-400 to-red-500',
    strong_sell: 'from-red-500 to-red-700',
  };

  return (
    <div className={`bg-gradient-to-r ${colors[type] || colors.hold} rounded-xl p-6`}>
      <div className="flex items-center justify-between">
        <div>
          <p className="text-white/80 text-sm uppercase tracking-wide">AI Recommendation</p>
          <p className="text-3xl font-bold text-white mt-1">
            {type.replace('_', ' ').toUpperCase()}
          </p>
        </div>
        <div className="text-right">
          <p className="text-5xl font-bold text-white">{score.toFixed(1)}</p>
          <p className="text-white/80 text-sm">/ 10</p>
        </div>
      </div>
      <div className="mt-4">
        <div className="flex justify-between text-sm text-white/80 mb-1">
          <span>Confidence</span>
          <span>{(confidence * 100).toFixed(0)}%</span>
        </div>
        <div className="w-full bg-white/20 rounded-full h-2">
          <div 
            className="bg-white rounded-full h-2 transition-all duration-500" 
            style={{ width: `${confidence * 100}%` }}
          />
        </div>
      </div>
    </div>
  );
});
RecommendationBadge.displayName = 'RecommendationBadge';

// Quick Trade Panel with Buy/Sell functionality
const QuickTradePanel = memo(({ 
  symbol, 
  stockName,
  currentPrice,
  recommendation 
}: { 
  symbol: string;
  stockName: string;
  currentPrice: number;
  recommendation?: string;
}) => {
  const [showModal, setShowModal] = useState(false);
  const [tradeType, setTradeType] = useState<'buy' | 'sell'>('buy');
  const [shares, setShares] = useState('');
  const queryClient = useQueryClient();

  const tradeMutation = useMutation({
    mutationFn: async (data: { type: 'buy' | 'sell'; shares: number }) => {
      const endpoint = data.type === 'buy' ? '/wallet/buy' : '/wallet/sell';
      const response = await apiClient.instance.post(endpoint, {
        stock_symbol: symbol,
        shares: data.shares,
      });
      return response.data;
    },
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['wallet'] });
      queryClient.invalidateQueries({ queryKey: ['positions'] });
      notificationService.success(data.message);
      setShowModal(false);
      setShares('');
    },
    onError: (error: any) => {
      notificationService.error(error.response?.data?.detail || 'Trade failed');
    },
  });

  const handleTrade = () => {
    const sharesNum = parseFloat(shares);
    if (isNaN(sharesNum) || sharesNum <= 0) {
      notificationService.error('Please enter a valid number of shares');
      return;
    }
    tradeMutation.mutate({ type: tradeType, shares: sharesNum });
  };

  const estimatedTotal = parseFloat(shares) * currentPrice || 0;

  const getRecommendationStyle = () => {
    if (recommendation === 'strong_buy' || recommendation === 'buy') {
      return 'border-emerald-500/50 bg-emerald-500/10';
    }
    if (recommendation === 'strong_sell' || recommendation === 'sell') {
      return 'border-red-500/50 bg-red-500/10';
    }
    return 'border-slate-700/50 bg-slate-800/50';
  };

  return (
    <>
      <div className={`rounded-xl p-4 mb-6 border ${getRecommendationStyle()}`}>
        <div className="flex items-center justify-between flex-wrap gap-4">
          <div className="flex items-center gap-4">
            <span className="text-2xl">💰</span>
            <div>
              <p className="text-white font-semibold">Quick Trade</p>
              <p className="text-slate-400 text-sm">
                {recommendation === 'strong_buy' && '🚀 AI strongly recommends buying'}
                {recommendation === 'buy' && '📈 AI recommends buying'}
                {recommendation === 'hold' && '⏸️ AI recommends holding'}
                {recommendation === 'sell' && '📉 AI recommends selling'}
                {recommendation === 'strong_sell' && '🔻 AI strongly recommends selling'}
                {!recommendation && 'Trade this stock with virtual money'}
              </p>
            </div>
          </div>
          <div className="flex gap-2">
            <button
              onClick={() => { setTradeType('buy'); setShowModal(true); }}
              className="px-6 py-2 bg-emerald-600 hover:bg-emerald-700 text-white font-semibold rounded-lg transition-colors"
            >
              📈 Buy
            </button>
            <button
              onClick={() => { setTradeType('sell'); setShowModal(true); }}
              className="px-6 py-2 bg-red-600 hover:bg-red-700 text-white font-semibold rounded-lg transition-colors"
            >
              📉 Sell
            </button>
          </div>
        </div>
      </div>

      {/* Trade Modal */}
      {showModal && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50">
          <div className="bg-slate-800 rounded-2xl p-6 max-w-md w-full mx-4 border border-slate-700">
            <div className="flex items-center justify-between mb-6">
              <h2 className="text-xl font-bold text-white">
                {tradeType === 'buy' ? '📈 Buy' : '📉 Sell'} {symbol}
              </h2>
              <button onClick={() => setShowModal(false)} className="text-slate-400 hover:text-white text-xl">
                ×
              </button>
            </div>

            <div className="bg-slate-700/50 rounded-lg p-4 mb-4">
              <p className="text-slate-400 text-sm">Current Price</p>
              <p className="text-2xl font-bold text-white font-mono">
                ${currentPrice.toFixed(2)}
              </p>
            </div>

            <div className="mb-4">
              <label className="block text-sm text-slate-400 mb-2">Shares</label>
              <input
                type="number"
                value={shares}
                onChange={(e) => setShares(e.target.value)}
                placeholder="100"
                className="w-full bg-slate-900 border border-slate-700 rounded-lg px-4 py-3 text-white text-xl font-mono focus:outline-none focus:border-indigo-500"
              />
            </div>

            <div className="bg-slate-700/30 rounded-lg p-3 mb-6">
              <div className="flex justify-between text-sm">
                <span className="text-slate-400">Estimated Total</span>
                <span className="text-white font-mono font-semibold">
                  ${estimatedTotal.toFixed(2)}
                </span>
              </div>
            </div>

            <div className="flex gap-3">
              <button
                onClick={handleTrade}
                disabled={tradeMutation.isPending}
                className={`flex-1 py-3 rounded-lg font-semibold transition-colors ${
                  tradeType === 'buy' 
                    ? 'bg-emerald-600 hover:bg-emerald-700 text-white'
                    : 'bg-red-600 hover:bg-red-700 text-white'
                } disabled:opacity-50`}
              >
                {tradeMutation.isPending ? 'Processing...' : `${tradeType === 'buy' ? 'Buy' : 'Sell'} ${symbol}`}
              </button>
              <button
                onClick={() => setShowModal(false)}
                className="flex-1 py-3 bg-slate-700 hover:bg-slate-600 text-white rounded-lg font-semibold transition-colors"
              >
                Cancel
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
});
QuickTradePanel.displayName = 'QuickTradePanel';

// Analysis card
const AnalysisCard = memo(({ analysis }: { analysis: any }) => {
  const [isExpanded, setIsExpanded] = useState(false);

  return (
    <div className="bg-slate-800/50 rounded-xl p-5 border border-slate-700/50">
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-3">
          <span className="px-3 py-1 bg-indigo-500/20 text-indigo-400 rounded-full text-sm font-medium">
            {analysis.analysisType}
          </span>
          <span className={`px-3 py-1 rounded-full text-sm font-medium ${
            analysis.status === 'completed'
              ? 'bg-emerald-500/20 text-emerald-400'
              : analysis.status === 'failed'
                ? 'bg-red-500/20 text-red-400'
                : 'bg-amber-500/20 text-amber-400'
          }`}>
            {analysis.status}
          </span>
        </div>
        <span className="text-xs text-slate-400">
          {new Date(analysis.createdAt).toLocaleString()}
        </span>
      </div>

      {analysis.confidence && (
        <p className="text-sm text-slate-300 mb-3">
          Confidence: <span className="text-white font-semibold">{(analysis.confidence * 100).toFixed(1)}%</span>
        </p>
      )}

      {analysis.result && (
        <>
          <button
            onClick={() => setIsExpanded(!isExpanded)}
            className="text-sm text-indigo-400 hover:text-indigo-300 transition-colors flex items-center gap-1"
          >
            {isExpanded ? '▼ Hide' : '▶ View'} Analysis Result
          </button>
          {isExpanded && (
            <div className="mt-3 bg-slate-900/50 rounded-lg p-4 max-h-64 overflow-y-auto">
              <pre className="text-xs text-slate-300 whitespace-pre-wrap font-mono">
                {typeof analysis.result === 'object'
                  ? JSON.stringify(analysis.result, null, 2)
                  : analysis.result}
              </pre>
            </div>
          )}
        </>
      )}
    </div>
  );
});
AnalysisCard.displayName = 'AnalysisCard';

// Quick Analysis Panel
const QuickAnalysisPanel = memo(({
  symbol,
  onAnalysisStart,
  onAnalysisComplete,
}: {
  symbol: string;
  onAnalysisStart: () => void;
  onAnalysisComplete: () => void;
}) => {
  const [selectedType, setSelectedType] = useState('comprehensive');
  const [isRunning, setIsRunning] = useState(false);
  const queryClient = useQueryClient();

  const analysisTypes = [
    { value: 'comprehensive', label: 'Comprehensive', icon: '📊', desc: 'Full analysis' },
    { value: 'technical', label: 'Technical', icon: '📈', desc: 'Price patterns' },
    { value: 'fundamental', label: 'Fundamental', icon: '💰', desc: 'Financials' },
    { value: 'sentiment', label: 'Sentiment', icon: '💬', desc: 'Market mood' },
  ];

  const analysisMutation = useMutation({
    mutationFn: async (type: string) => {
      const response = await apiClient.instance.post('/analysis', {
        symbol: symbol,
        analysis_type: type,
      });
      return response.data;
    },
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['stock', 'detail', symbol] });
      queryClient.invalidateQueries({ queryKey: ['analysis'] });
      
      // Check if analysis is pending or completed
      if (data.status === 'pending') {
        notificationService.success('Analysis started! It will complete shortly.');
        // Poll for completion
        const pollInterval = setInterval(async () => {
          try {
            const checkResponse = await apiClient.instance.get(`/analysis/${data.id}`);
            if (checkResponse.data.status === 'completed') {
              clearInterval(pollInterval);
              queryClient.invalidateQueries({ queryKey: ['stock', 'detail', symbol] });
              notificationService.success('Analysis completed!');
              onAnalysisComplete();
            } else if (checkResponse.data.status === 'failed') {
              clearInterval(pollInterval);
              notificationService.error('Analysis failed');
            }
          } catch (err) {
            // Ignore polling errors
          }
        }, 3000);
        
        // Stop polling after 5 minutes
        setTimeout(() => clearInterval(pollInterval), 300000);
      } else {
        notificationService.success('Analysis completed!');
        onAnalysisComplete();
      }
      setIsRunning(false);
    },
    onError: (error: any) => {
      const errorMessage = error.response?.data?.detail || error.message || 'Analysis failed';
      notificationService.error(`Analysis failed: ${errorMessage}`);
      setIsRunning(false);
      console.error('Analysis error:', error);
    },
  });

  const handleRunAnalysis = () => {
    setIsRunning(true);
    onAnalysisStart();
    analysisMutation.mutate(selectedType);
  };

  return (
    <div className="bg-slate-800/50 rounded-xl p-4 border border-slate-700/50 mb-6">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-white font-semibold flex items-center gap-2">
          🤖 Quick AI Analysis
        </h3>
        {isRunning && (
          <span className="text-sm text-indigo-400 animate-pulse">
            Analyzing...
          </span>
        )}
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-2 mb-4">
        {analysisTypes.map((type) => (
          <button
            key={type.value}
            onClick={() => setSelectedType(type.value)}
            className={`p-3 rounded-lg text-left transition-all ${
              selectedType === type.value
                ? 'bg-indigo-500/20 border border-indigo-500/50'
                : 'bg-slate-700/30 border border-slate-700/50 hover:bg-slate-700/50'
            }`}
          >
            <div className="flex items-center gap-2 mb-1">
              <span>{type.icon}</span>
              <span className="text-white text-sm font-medium">{type.label}</span>
            </div>
            <p className="text-xs text-slate-400">{type.desc}</p>
          </button>
        ))}
      </div>

      <Button
        onClick={handleRunAnalysis}
        variant="primary"
        className="w-full bg-gradient-to-r from-indigo-600 to-purple-600 hover:from-indigo-700 hover:to-purple-700"
        disabled={isRunning || analysisMutation.isPending}
      >
        {isRunning || analysisMutation.isPending ? (
          <div className="flex items-center justify-center gap-2">
            <svg className="animate-spin h-5 w-5" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
            </svg>
            <span>Running {selectedType} analysis...</span>
          </div>
        ) : (
          <div className="flex items-center justify-center gap-2">
            <span>🤖</span>
            <span>Run {selectedType.charAt(0).toUpperCase() + selectedType.slice(1)} Analysis</span>
          </div>
        )}
      </Button>
      
      {isRunning && (
        <div className="mt-3 bg-indigo-500/10 border border-indigo-500/30 rounded-lg p-3">
          <p className="text-sm text-indigo-300 flex items-center gap-2">
            <svg className="animate-pulse h-4 w-4" fill="currentColor" viewBox="0 0 20 20">
              <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm1-12a1 1 0 10-2 0v4a1 1 0 00.293.707l2.828 2.829a1 1 0 101.415-1.415L11 9.586V6z" clipRule="evenodd" />
            </svg>
            Analysis is processing. This may take a few moments...
          </p>
        </div>
      )}
    </div>
  );
});
QuickAnalysisPanel.displayName = 'QuickAnalysisPanel';

export default function StockDetailPage() {
  useAuth('/login');
  const router = useRouter();
  const { symbol } = router.query;
  const queryClient = useQueryClient();

  // State
  const [selectedPeriod, setSelectedPeriod] = useState<typeof TIME_PERIODS[number]>(TIME_PERIODS[2]); // Default 1M
  const [wsClient, setWsClient] = useState<WebSocketClient | null>(null);
  const [realTimePrice, setRealTimePrice] = useState<number | null>(null);
  const [previousPrice, setPreviousPrice] = useState<number | null>(null);
  const [lastUpdate, setLastUpdate] = useState<Date | null>(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);

  // Fetch stock detail
  const { data: stockDetail, isLoading, error, refetch } = useQuery<StockDetail>({
    queryKey: ['stock', 'detail', symbol, selectedPeriod.value],
    queryFn: () =>
      stockRepository.getDetail(symbol as string, {
        includeAnalysis: true,
        includeRecommendation: true,
        includeHistory: true,
        historyPeriod: selectedPeriod.value,
      }),
    enabled: !!symbol,
    staleTime: 30000,
    gcTime: 300000,
    retry: 2,
  });

  // Check if stock is in watchlist (after stockDetail is fetched)
  const { data: isInWatchlist, refetch: refetchWatchlist } = useQuery<boolean>({
    queryKey: ['watchlist', 'check', stockDetail?.id],
    queryFn: () => {
      if (!stockDetail?.id) return false;
      return watchlistRepository.checkWatchlist(stockDetail.id);
    },
    enabled: !!stockDetail?.id,
  });

  // Watchlist mutations
  const addToWatchlistMutation = useMutation({
    mutationFn: (stockId: number) => watchlistRepository.addToWatchlist(stockId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['watchlist'] });
      refetchWatchlist();
      notificationService.success('Added to watchlist');
    },
    onError: (error: any) => {
      notificationService.error(error.response?.data?.detail || 'Failed to add to watchlist');
    },
  });

  const removeFromWatchlistMutation = useMutation({
    mutationFn: (stockId: number) => watchlistRepository.removeFromWatchlist(stockId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['watchlist'] });
      refetchWatchlist();
      notificationService.success('Removed from watchlist');
    },
    onError: (error: any) => {
      notificationService.error(error.response?.data?.detail || 'Failed to remove from watchlist');
    },
  });

  // Handle period change
  const handlePeriodChange = useCallback((period: typeof TIME_PERIODS[number]) => {
    setSelectedPeriod(period);
  }, []);

  // WebSocket for real-time updates
  useEffect(() => {
    if (!symbol || !stockDetail) return;

    const wsUrl = process.env.NEXT_PUBLIC_WS_URL || 'ws://localhost:8000';
    const client = new WebSocketClient(wsUrl, authService);

    client.connect()
      .then(() => {
        setWsClient(client);

        client.on('price_update', (data: any) => {
          if (data.symbol === symbol) {
            setPreviousPrice(realTimePrice);
            setRealTimePrice(data.data.price);
            setLastUpdate(new Date());
          }
        });

        client.on('analysis_update', () => {
          notificationService.success('New analysis completed!');
          refetch();
        });
      })
      .catch(console.error);

    return () => {
      client.disconnect();
    };
  }, [symbol, stockDetail, refetch]);

  const handleNewAnalysis = () => {
    router.push(`/analysis/create?stock=${symbol}`);
  };

  // Loading
  if (isLoading) {
    return (
      <MainLayout>
        <div className="min-h-screen bg-slate-900 p-6">
          <Skeleton className="h-8 w-32 bg-slate-800 mb-4" />
          <Skeleton className="h-16 w-64 bg-slate-800 mb-6" />
          <SkeletonChart height={400} />
        </div>
      </MainLayout>
    );
  }

  // Error
  if (error || !stockDetail) {
    return (
      <MainLayout>
        <div className="min-h-screen bg-slate-900 flex items-center justify-center">
          <div className="text-center">
            <div className="text-6xl mb-4">📉</div>
            <h2 className="text-2xl font-bold text-white mb-2">Stock Not Found</h2>
            <p className="text-slate-400 mb-6">Unable to load data for {symbol}</p>
            <Button onClick={() => router.push('/stocks')} variant="primary">
              Back to Search
            </Button>
          </div>
        </div>
      </MainLayout>
    );
  }

  const currentPrice = realTimePrice || stockDetail.currentPrice?.price || 0;
  const priceChange = stockDetail.priceChange24h || 0;
  const priceChangePercent = stockDetail.priceChangePercent24h || 0;

  // Format chart data
  const chartData = stockDetail.historicalPrices?.map((p: any) => ({
    date: new Date(p.timestamp).toLocaleDateString('en-US', { 
      month: 'short', 
      day: 'numeric',
      ...(selectedPeriod.value === '1d' || selectedPeriod.value === '5d' 
        ? { hour: '2-digit', minute: '2-digit' } 
        : {})
    }),
    timestamp: p.timestamp,
    price: p.price || p.close,
    open: p.open,
    high: p.high,
    low: p.low,
    close: p.close,
    volume: p.volume,
  })) || [];

  return (
    <MainLayout>
      {/* Custom CSS for flash animation */}
      <style jsx global>{`
        @keyframes flash-green {
          0%, 100% { background-color: transparent; }
          50% { background-color: rgba(16, 185, 129, 0.3); }
        }
        @keyframes flash-red {
          0%, 100% { background-color: transparent; }
          50% { background-color: rgba(239, 68, 68, 0.3); }
        }
        .animate-flash-green { animation: flash-green 0.5s ease-out; }
        .animate-flash-red { animation: flash-red 0.5s ease-out; }
      `}</style>

      <div className="min-h-screen bg-gradient-to-b from-slate-900 via-slate-900 to-slate-800">
        <div className="max-w-7xl mx-auto px-4 py-6">
          {/* Header */}
          <div className="flex items-center justify-between mb-6">
            <button
              onClick={() => router.push('/stocks')}
              className="text-slate-400 hover:text-white transition-colors flex items-center gap-2"
            >
              ← Back to Search
            </button>
            <div className="flex items-center gap-3">
              {wsClient?.isConnected && (
                <span className="flex items-center gap-2 text-sm text-emerald-400 bg-emerald-500/10 px-3 py-1.5 rounded-full">
                  <span className="w-2 h-2 bg-emerald-500 rounded-full animate-pulse" />
                  Live
                </span>
              )}
              {lastUpdate && (
                <span className="text-xs text-slate-500">
                  Updated: {lastUpdate.toLocaleTimeString()}
                </span>
              )}
            </div>
          </div>

          {/* Stock Header */}
          <div className="mb-8">
            <div className="flex items-start justify-between">
              <div>
                <div className="flex items-center gap-4 mb-2">
                  <h1 className="text-4xl font-bold text-white">{stockDetail.symbol}</h1>
                  <span className="px-3 py-1 bg-slate-800 text-slate-300 rounded-lg text-sm">
                    {stockDetail.exchange}
                  </span>
                  {stockDetail.id && (
                    <button
                      onClick={() => {
                        if (isInWatchlist) {
                          if (confirm('Remove this stock from your watchlist?')) {
                            removeFromWatchlistMutation.mutate(stockDetail.id);
                          }
                        } else {
                          addToWatchlistMutation.mutate(stockDetail.id);
                        }
                      }}
                      disabled={addToWatchlistMutation.isPending || removeFromWatchlistMutation.isPending}
                      className={`px-4 py-2 rounded-lg text-sm font-medium transition-all flex items-center gap-2 ${
                        isInWatchlist
                          ? 'bg-emerald-500/20 text-emerald-400 hover:bg-red-500/20 hover:text-red-400 border border-emerald-500/50 hover:border-red-500/50'
                          : 'bg-slate-800 text-slate-300 hover:bg-slate-700 border border-slate-700'
                      }`}
                      title={isInWatchlist ? 'Click to remove from watchlist' : 'Click to add to watchlist'}
                    >
                      {isInWatchlist ? (
                        <>
                          <span className="text-lg">✓</span>
                          <span>Added - Click to Remove</span>
                        </>
                      ) : (
                        <>
                          <span className="text-lg">☆</span>
                          <span>Add to Watchlist</span>
                        </>
                      )}
                    </button>
                  )}
                </div>
                <p className="text-xl text-slate-400">{stockDetail.name}</p>
                <p className="text-sm text-slate-500 mt-1">
                  {stockDetail.sector || 'N/A'} • {stockDetail.industry || 'N/A'}
                </p>
              </div>
              <div className="text-right">
                <LivePrice
                  price={currentPrice}
                  previousPrice={previousPrice || undefined}
                  change={priceChange}
                  changePercent={priceChangePercent}
                  symbol={stockDetail.symbol}
                />
              </div>
            </div>
          </div>

          {/* Market Stats */}
          <div className="mb-6">
            <MarketStats stockDetail={stockDetail} />
          </div>

          {/* Quick Trade Buttons */}
          <QuickTradePanel 
            symbol={stockDetail.symbol} 
            stockName={stockDetail.name}
            currentPrice={currentPrice}
            recommendation={stockDetail.latestRecommendation?.recommendationType}
          />

          {/* Quick Analysis Panel */}
          <QuickAnalysisPanel
            symbol={stockDetail.symbol}
            onAnalysisStart={() => setIsAnalyzing(true)}
            onAnalysisComplete={() => {
              setIsAnalyzing(false);
              refetch();
            }}
          />

          {/* Time Period Selector */}
          <div className="flex items-center justify-between mb-4">
            <div className="flex gap-2">
              {TIME_PERIODS.map((period) => (
                <button
                  key={period.value}
                  onClick={() => handlePeriodChange(period)}
                  className={`px-4 py-2 rounded-lg text-sm font-medium transition-all ${
                    selectedPeriod.value === period.value
                      ? 'bg-indigo-500 text-white'
                      : 'bg-slate-800 text-slate-400 hover:bg-slate-700 hover:text-white'
                  }`}
                >
                  {period.label}
                </button>
              ))}
            </div>
            <div className="flex gap-2">
              <Button onClick={() => refetch()} variant="secondary" size="sm">
                ↻ Refresh
              </Button>
            </div>
          </div>

          {/* Price Chart */}
          <div className="mb-8">
            <Suspense fallback={<SkeletonChart height={400} />}>
              <PriceChart 
                data={chartData} 
                height={400}
                showVolume={true}
                priceChange={priceChange}
              />
            </Suspense>
          </div>

          {/* Two Column Layout */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
            {/* Recommendation */}
            <div>
              <h2 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
                <span>💡</span> AI Recommendation
              </h2>
              {stockDetail.latestRecommendation ? (
                <div>
                  <RecommendationBadge
                    type={stockDetail.latestRecommendation.recommendationType}
                    score={stockDetail.latestRecommendation.score || 0}
                    confidence={stockDetail.latestRecommendation.confidence || 0}
                  />
                  <div className="mt-4 bg-slate-800/50 rounded-xl p-4 border border-slate-700/50">
                    <p className="text-sm text-slate-400 mb-2">Reasoning</p>
                    <p className="text-slate-200">{stockDetail.latestRecommendation.reasoning}</p>
                    <p className="text-xs text-slate-500 mt-3">
                      Generated: {new Date(stockDetail.latestRecommendation.createdAt).toLocaleString()}
                    </p>
                  </div>
                </div>
              ) : (
                <div className="bg-slate-800/50 rounded-xl p-8 border border-slate-700/50 text-center">
                  <div className="text-4xl mb-3">🤖</div>
                  <p className="text-slate-400 mb-4">No AI recommendation yet</p>
                  <Button onClick={handleNewAnalysis} variant="primary">
                    Generate Recommendation
                  </Button>
                </div>
              )}
            </div>

            {/* Latest Analysis */}
            <div>
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-lg font-semibold text-white flex items-center gap-2">
                  <span>📊</span> Latest Analysis
                </h2>
                <Button onClick={handleNewAnalysis} variant="secondary" size="sm">
                  + New
                </Button>
              </div>
              {stockDetail.latestAnalysis ? (
                <AnalysisCard analysis={stockDetail.latestAnalysis} />
              ) : (
                <div className="bg-slate-800/50 rounded-xl p-8 border border-slate-700/50 text-center">
                  <div className="text-4xl mb-3">📈</div>
                  <p className="text-slate-400 mb-4">No analysis available</p>
                  <Button onClick={handleNewAnalysis} variant="primary">
                    Run First Analysis
                  </Button>
                </div>
              )}
            </div>
          </div>

          {/* Analysis History */}
          {stockDetail.allAnalyses && stockDetail.allAnalyses.length > 1 && (
            <div className="mb-8">
              <h2 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
                <span>📜</span> Analysis History ({stockDetail.allAnalyses.length})
              </h2>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {stockDetail.allAnalyses.slice(1, 5).map((analysis: any) => (
                  <AnalysisCard key={analysis.id} analysis={analysis} />
                ))}
              </div>
              {stockDetail.allAnalyses.length > 5 && (
                <button className="mt-4 text-indigo-400 hover:text-indigo-300 text-sm">
                  View all {stockDetail.allAnalyses.length} analyses →
                </button>
              )}
            </div>
          )}

          {/* Auto-Analysis Status */}
          {stockDetail.automationStatus?.autoAnalysisStarted && (
            <div className="fixed bottom-6 right-6 bg-indigo-600 text-white px-6 py-4 rounded-xl shadow-2xl flex items-center gap-4 animate-pulse">
              <svg className="animate-spin h-5 w-5" viewBox="0 0 24 24">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
              </svg>
              <div>
                <p className="font-semibold">AI Analysis in Progress</p>
                <p className="text-sm text-white/80">{stockDetail.automationStatus.message}</p>
              </div>
              <Button variant="secondary" size="sm" onClick={() => refetch()}>
                Refresh
              </Button>
            </div>
          )}
        </div>
      </div>
    </MainLayout>
  );
}
