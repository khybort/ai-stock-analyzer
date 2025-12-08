/**
 * Stock Detail Page - Optimized with Progressive Loading
 * Clean Architecture - Presentation Layer
 */
import { useEffect, useState, memo, Suspense } from 'react';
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
  SkeletonText,
} from '@/presentation/components/common/Skeleton';

// Lazy load heavy chart component
const PriceChart = dynamic(() => import('./components/PriceChart'), {
  loading: () => <SkeletonChart height={300} />,
  ssr: false,
});

// Initialize services once (singleton)
const authService = new AuthService();
const apiClient = new ApiClient(
  process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000',
  authService
);
const stockRepository = new StockRepository(apiClient);

// Memoized Stock Header Skeleton
const StockHeaderSkeleton = () => (
  <div className="bg-white shadow-sm rounded-xl border border-gray-100 p-6 mb-6">
    <div className="flex flex-col md:flex-row md:items-baseline md:justify-between gap-4">
      <div className="space-y-2">
        <Skeleton className="h-8 w-64" />
        <Skeleton className="h-4 w-40" />
      </div>
      <div className="text-right space-y-2">
        <Skeleton className="h-10 w-32 ml-auto" />
        <Skeleton className="h-5 w-24 ml-auto" />
      </div>
    </div>
    <div className="grid grid-cols-4 gap-4 mt-6 pt-6 border-t border-gray-100">
      {[1, 2, 3, 4].map((i) => (
        <div key={i} className="space-y-1">
          <Skeleton className="h-3 w-12" />
          <Skeleton className="h-5 w-20" />
        </div>
      ))}
    </div>
  </div>
);

// Memoized Price Display
const PriceDisplay = memo(({
  currentPrice,
  priceChange,
  priceChangePercent,
  stockDetail,
}: {
  currentPrice: number;
  priceChange: number;
  priceChangePercent: number;
  stockDetail: StockDetail;
}) => {
  const isPositive = priceChange >= 0;

  return (
    <div className="bg-white shadow-sm rounded-xl border border-gray-100 p-6 mb-6">
      <div className="flex items-baseline justify-between">
        <div>
          <p className="text-sm text-gray-500">Current Price</p>
          <p className="text-4xl font-bold text-gray-900 mt-1">
            ${typeof currentPrice === 'number' ? currentPrice.toFixed(2) : 'N/A'}
          </p>
        </div>
        <div className="text-right">
          <p className={`text-2xl font-semibold ${isPositive ? 'text-emerald-600' : 'text-red-600'}`}>
            {isPositive ? '+' : ''}
            {typeof priceChange === 'number' ? priceChange.toFixed(2) : '0.00'} (
            {isPositive ? '+' : ''}
            {typeof priceChangePercent === 'number' ? priceChangePercent.toFixed(2) : '0.00'}%)
          </p>
          <p className="text-sm text-gray-500 mt-1">24h change</p>
        </div>
      </div>
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-6 pt-6 border-t border-gray-100">
        <div>
          <p className="text-sm text-gray-500">Volume</p>
          <p className="text-lg font-semibold text-gray-900">
            {stockDetail.currentPrice?.volume?.toLocaleString() || 'N/A'}
          </p>
        </div>
        <div>
          <p className="text-sm text-gray-500">High</p>
          <p className="text-lg font-semibold text-gray-900">
            ${stockDetail.currentPrice?.highPrice?.toFixed(2) || 'N/A'}
          </p>
        </div>
        <div>
          <p className="text-sm text-gray-500">Low</p>
          <p className="text-lg font-semibold text-gray-900">
            ${stockDetail.currentPrice?.lowPrice?.toFixed(2) || 'N/A'}
          </p>
        </div>
        <div>
          <p className="text-sm text-gray-500">Open</p>
          <p className="text-lg font-semibold text-gray-900">
            ${stockDetail.currentPrice?.openPrice?.toFixed(2) || 'N/A'}
          </p>
        </div>
      </div>
    </div>
  );
});
PriceDisplay.displayName = 'PriceDisplay';

// Memoized Recommendation Card
const RecommendationCard = memo(({ recommendation }: { recommendation: any }) => (
  <div className="bg-white shadow-sm rounded-xl border border-gray-100 p-6">
    <h2 className="text-lg font-semibold text-gray-900 mb-4">Latest Recommendation</h2>
    <div className="flex items-center justify-between mb-4">
      <span
        className={`px-3 py-1 rounded-full text-sm font-semibold ${
          recommendation.recommendationType === 'buy' ||
          recommendation.recommendationType === 'strong_buy'
            ? 'bg-emerald-100 text-emerald-800'
            : recommendation.recommendationType === 'sell' ||
              recommendation.recommendationType === 'strong_sell'
            ? 'bg-red-100 text-red-800'
            : 'bg-amber-100 text-amber-800'
        }`}
      >
        {recommendation.recommendationType.replace('_', ' ').toUpperCase()}
      </span>
      <span className="text-2xl font-bold text-gray-900">
        {typeof recommendation.score === 'number' ? recommendation.score.toFixed(1) : recommendation.score}
      </span>
    </div>
    <p className="text-sm text-gray-600 mb-2">
      Confidence: {(recommendation.confidence * 100).toFixed(1)}%
    </p>
    <p className="text-gray-700 line-clamp-3">{recommendation.reasoning}</p>
    <p className="text-xs text-gray-400 mt-4">
      Updated: {new Date(recommendation.createdAt).toLocaleDateString()}
    </p>
  </div>
));
RecommendationCard.displayName = 'RecommendationCard';

// Memoized Analysis Card
const AnalysisCard = memo(({ analysis, onNewAnalysis }: { analysis: any; onNewAnalysis: () => void }) => (
  <div className="bg-white shadow-sm rounded-xl border border-gray-100 p-6">
    <div className="flex items-center justify-between mb-4">
      <h2 className="text-lg font-semibold text-gray-900">Latest Analysis</h2>
      <Button onClick={onNewAnalysis} variant="primary" size="sm">
        Run New Analysis
      </Button>
    </div>
    {analysis ? (
      <div>
        <div className="flex flex-wrap items-center gap-2 mb-4">
          <span className="px-3 py-1 bg-indigo-100 text-indigo-800 rounded-full text-sm font-medium">
            {analysis.analysisType}
          </span>
          <span className={`px-3 py-1 rounded-full text-sm font-medium ${
            analysis.status === 'completed' ? 'bg-emerald-100 text-emerald-800' :
            analysis.status === 'failed' ? 'bg-red-100 text-red-800' :
            'bg-amber-100 text-amber-800'
          }`}>
            {analysis.status}
          </span>
          {analysis.confidence && (
            <span className="text-sm text-gray-600">
              Confidence: {(analysis.confidence * 100).toFixed(1)}%
            </span>
          )}
        </div>
        {analysis.result && (
          <details className="group">
            <summary className="cursor-pointer text-sm text-indigo-600 hover:text-indigo-700 mb-2">
              View Analysis Result
            </summary>
            <div className="bg-gray-50 rounded-lg p-4 mt-2 max-h-64 overflow-y-auto">
              <pre className="text-xs text-gray-700 whitespace-pre-wrap">
                {typeof analysis.result === 'object' 
                  ? JSON.stringify(analysis.result, null, 2)
                  : analysis.result}
              </pre>
            </div>
          </details>
        )}
        <p className="text-xs text-gray-400 mt-4">
          Created: {new Date(analysis.createdAt).toLocaleDateString()}
        </p>
      </div>
    ) : (
      <div className="text-center py-6">
        <p className="text-gray-500 mb-4">No analysis available yet.</p>
        <Button onClick={onNewAnalysis} variant="primary">
          Run First Analysis
        </Button>
      </div>
    )}
  </div>
));
AnalysisCard.displayName = 'AnalysisCard';

export default function StockDetailPage() {
  useAuth('/login');
  const router = useRouter();
  const { symbol } = router.query;
  const [wsClient, setWsClient] = useState<WebSocketClient | null>(null);
  const [realTimePrice, setRealTimePrice] = useState<number | null>(null);

  // Optimized query with stale time and cache
  const { data: stockDetail, isLoading, error, refetch } = useQuery<StockDetail>({
    queryKey: ['stock', 'detail', symbol],
    queryFn: () =>
      stockRepository.getDetail(symbol as string, {
        includeAnalysis: true,
        includeRecommendation: true,
        includeHistory: true,
        historyPeriod: '1mo',
      }),
    enabled: !!symbol,
    staleTime: 30000, // 30 seconds
    gcTime: 300000, // 5 minutes cache
    retry: 2,
  });

  // WebSocket connection for real-time updates
  useEffect(() => {
    if (!symbol || !stockDetail) return;

    const wsUrl = process.env.NEXT_PUBLIC_WS_URL || 'ws://localhost:8000';
    const client = new WebSocketClient(wsUrl, authService);

    client
      .connect()
      .then(() => {
        setWsClient(client);

        client.on('price_update', (data: any) => {
          if (data.symbol === symbol) {
            setRealTimePrice(data.data.price);
          }
        });

        client.on('analysis_update', (data: any) => {
          if (data.symbol === symbol) {
            notificationService.success('New analysis completed!', { duration: 3000 });
            refetch();
          }
        });
      })
      .catch((error) => {
        console.error('WebSocket connection failed:', error);
      });

    return () => {
      client.disconnect();
    };
  }, [symbol, stockDetail, refetch]);

  const handleNewAnalysis = () => {
    router.push(`/analysis/create?stock=${symbol}`);
  };

  // Loading state with skeleton
  if (isLoading) {
    return (
      <MainLayout>
        <div className="px-4 py-6 sm:px-0">
          <div className="mb-6 space-y-2">
            <Skeleton className="h-8 w-24" />
            <Skeleton className="h-10 w-72" />
            <Skeleton className="h-4 w-48" />
          </div>
          <StockHeaderSkeleton />
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <SkeletonChart height={300} />
            <SkeletonCard />
          </div>
          <div className="mt-6">
            <SkeletonCard />
          </div>
        </div>
      </MainLayout>
    );
  }

  // Error state
  if (error) {
    return (
      <MainLayout>
        <div className="text-center py-12">
          <div className="text-red-500 text-5xl mb-4">⚠️</div>
          <h2 className="text-xl font-semibold text-gray-900 mb-2">Error Loading Stock</h2>
          <p className="text-gray-500 mb-4">Unable to fetch stock details. Please try again.</p>
          <div className="space-x-4">
            <Button onClick={() => refetch()} variant="primary">
              Retry
            </Button>
            <Button onClick={() => router.push('/stocks')} variant="secondary">
              Back to Search
            </Button>
          </div>
        </div>
      </MainLayout>
    );
  }

  // No data state
  if (!stockDetail) {
    return (
      <MainLayout>
        <div className="text-center py-12">
          <div className="text-gray-400 text-5xl mb-4">🔍</div>
          <h2 className="text-xl font-semibold text-gray-900 mb-2">Stock Not Found</h2>
          <p className="text-gray-500 mb-4">The stock symbol "{symbol}" could not be found.</p>
          <Button onClick={() => router.push('/stocks')} variant="primary">
            Back to Search
          </Button>
        </div>
      </MainLayout>
    );
  }

  const currentPrice = realTimePrice || stockDetail.currentPrice?.price || 0;
  const priceChange = stockDetail.priceChange24h || 0;
  const priceChangePercent = stockDetail.priceChangePercent24h || 0;

  // Format historical data for chart
  const chartData =
    stockDetail.historicalPrices?.map((price: any) => ({
      date: new Date(price.timestamp).toLocaleDateString('en-US', { month: 'short', day: 'numeric' }),
      price: price.price || price.close,
      open: price.open,
      high: price.high,
      low: price.low,
      close: price.close,
    })) || [];

  return (
    <MainLayout>
      <div className="px-4 py-6 sm:px-0">
        {/* Header */}
        <div className="mb-6">
          <Button
            onClick={() => router.push('/stocks')}
            variant="secondary"
            size="sm"
            className="mb-4"
          >
            ← Back to Search
          </Button>
          <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
            <div>
              <h1 className="text-3xl font-bold text-gray-900">
                {stockDetail.stock.symbol}
                <span className="text-lg font-normal text-gray-500 ml-3">
                  {stockDetail.stock.name}
                </span>
              </h1>
              <p className="mt-1 text-sm text-gray-500">
                {stockDetail.stock.exchange} • {stockDetail.stock.sector || 'N/A'} • {stockDetail.stock.industry || 'N/A'}
              </p>
            </div>
            <div className="flex items-center space-x-2">
              {wsClient?.isConnected && (
                <span className="flex items-center text-sm text-emerald-600 bg-emerald-50 px-3 py-1 rounded-full">
                  <span className="w-2 h-2 bg-emerald-500 rounded-full mr-2 animate-pulse"></span>
                  Live
                </span>
              )}
            </div>
          </div>
        </div>

        {/* Auto-Analysis Notification */}
        {stockDetail.automationStatus?.autoAnalysisStarted && (
          <div className="bg-blue-50 border border-blue-200 rounded-xl p-4 mb-6">
            <div className="flex items-center">
              <div className="flex-shrink-0">
                <svg className="animate-spin h-5 w-5 text-blue-500 mr-3" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                </svg>
              </div>
              <div>
                <p className="text-sm font-medium text-blue-800">
                  🤖 AI Analysis in Progress
                </p>
                <p className="text-sm text-blue-600">
                  {stockDetail.automationStatus.message || 'Generating your first analysis automatically...'}
                </p>
              </div>
              <Button 
                variant="secondary" 
                size="sm" 
                className="ml-auto"
                onClick={() => refetch()}
              >
                Refresh
              </Button>
            </div>
          </div>
        )}

        {/* Price Display */}
        {stockDetail.currentPrice ? (
          <PriceDisplay
            currentPrice={currentPrice}
            priceChange={priceChange}
            priceChangePercent={priceChangePercent}
            stockDetail={stockDetail}
          />
        ) : (
          <div className="bg-amber-50 border border-amber-200 rounded-xl p-6 mb-6">
            <div className="flex items-center space-x-3">
              <span className="text-2xl">⚠️</span>
              <div>
                <h3 className="font-semibold text-amber-800">Price Data Unavailable</h3>
                <p className="text-sm text-amber-700">
                  Real-time price data is temporarily unavailable. This may be due to market hours or API limits.
                </p>
              </div>
            </div>
          </div>
        )}

        {/* Two Column Layout */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
          {/* Price Chart - Lazy Loaded */}
          <div className="bg-white shadow-sm rounded-xl border border-gray-100 p-6">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">Price History (1 Month)</h2>
            {chartData.length > 0 ? (
              <Suspense fallback={<SkeletonChart height={250} />}>
                <PriceChart data={chartData} />
              </Suspense>
            ) : (
              <div className="flex items-center justify-center h-64 text-gray-500">
                No historical data available
              </div>
            )}
          </div>

          {/* Recommendation */}
          {stockDetail.latestRecommendation ? (
            <RecommendationCard recommendation={stockDetail.latestRecommendation} />
          ) : (
            <div className="bg-white shadow-sm rounded-xl border border-gray-100 p-6">
              <h2 className="text-lg font-semibold text-gray-900 mb-4">Latest Recommendation</h2>
              <div className="text-center py-6">
                <p className="text-gray-500 mb-4">No recommendations yet</p>
                <Button onClick={handleNewAnalysis} variant="primary" size="sm">
                  Generate Recommendation
                </Button>
              </div>
            </div>
          )}
        </div>

        {/* Analysis Section */}
        <AnalysisCard 
          analysis={stockDetail.latestAnalysis} 
          onNewAnalysis={handleNewAnalysis} 
        />

        {/* Analysis History - Lazy Loaded */}
        {stockDetail.allAnalyses && stockDetail.allAnalyses.length > 1 && (
          <details className="mt-6 group">
            <summary className="cursor-pointer bg-white shadow-sm rounded-xl border border-gray-100 p-4 hover:bg-gray-50 transition-colors">
              <span className="font-semibold text-gray-900">
                Analysis History ({stockDetail.allAnalyses.length} total)
              </span>
            </summary>
            <div className="bg-white shadow-sm rounded-b-xl border border-t-0 border-gray-100 p-6">
              <div className="space-y-3 max-h-64 overflow-y-auto">
                {stockDetail.allAnalyses.slice(1).map((analysis: any) => (
                  <div
                    key={analysis.id}
                    className="flex items-center justify-between py-2 border-b border-gray-100 last:border-b-0"
                  >
                    <div className="flex items-center space-x-2">
                      <span className="px-2 py-1 bg-indigo-100 text-indigo-800 rounded text-xs font-medium">
                        {analysis.analysisType}
                      </span>
                      <span className={`px-2 py-1 rounded text-xs font-medium ${
                        analysis.status === 'completed' ? 'bg-emerald-100 text-emerald-800' :
                        analysis.status === 'failed' ? 'bg-red-100 text-red-800' :
                        'bg-amber-100 text-amber-800'
                      }`}>
                        {analysis.status}
                      </span>
                    </div>
                    <span className="text-xs text-gray-400">
                      {new Date(analysis.createdAt).toLocaleDateString()}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </details>
        )}
      </div>
    </MainLayout>
  );
}
