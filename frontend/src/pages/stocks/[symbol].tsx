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
import { useQuery } from '@tanstack/react-query';
import Button from '@/presentation/components/common/Button';
import { notificationService } from '@/infrastructure/services/NotificationService';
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

export default function StockDetailPage() {
  useAuth('/login');
  const router = useRouter();
  const { symbol } = router.query;
  
  // State
  const [selectedPeriod, setSelectedPeriod] = useState<typeof TIME_PERIODS[number]>(TIME_PERIODS[2]); // Default 1M
  const [wsClient, setWsClient] = useState<WebSocketClient | null>(null);
  const [realTimePrice, setRealTimePrice] = useState<number | null>(null);
  const [previousPrice, setPreviousPrice] = useState<number | null>(null);
  const [lastUpdate, setLastUpdate] = useState<Date | null>(null);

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
              <Button onClick={handleNewAnalysis} variant="primary" size="sm">
                🤖 Run AI Analysis
              </Button>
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
