/**
 * Stock Detail Page
 * Clean Architecture - Presentation Layer
 * Real-time data, analysis, and recommendation
 */
import { useEffect, useState } from 'react';
import { useRouter } from 'next/router';
import MainLayout from '@/presentation/layouts/MainLayout';
import { useAuth } from '@/presentation/hooks/useAuth';
import { StockRepository } from '@/infrastructure/repositories/StockRepository';
import { ApiClient } from '@/infrastructure/clients/ApiClient';
import { AuthService } from '@/infrastructure/services/AuthService';
import { WebSocketClient } from '@/infrastructure/clients/WebSocketClient';
import { StockDetail } from '@/domain/entities/Stock';
import { useQuery } from '@tanstack/react-query';
import Button from '@/presentation/components/common/Button';
import { toast } from 'react-hot-toast';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { FinancialsRepository } from '@/infrastructure/repositories/FinancialsRepository';
import { FinancialsData } from '@/domain/entities/Financials';
import { FinancialStatements } from '@/presentation/components/fundamentals/FinancialStatements';
import { DCFValuation } from '@/presentation/components/fundamentals/DCFValuation';
import { TabNav } from '@/presentation/components/common/TabNav';

const authService = new AuthService();
const apiClient = new ApiClient(process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000', authService);
const stockRepository = new StockRepository(apiClient);
const financialsRepository = new FinancialsRepository(apiClient);

const TABS = ['Overview', 'Fundamentals', 'Sentiment', 'Analysis'] as const;
type Tab = typeof TABS[number];

export default function StockDetailPage() {
  useAuth('/login');
  const router = useRouter();
  const { symbol } = router.query;
  const [wsClient, setWsClient] = useState<WebSocketClient | null>(null);
  const [realTimePrice, setRealTimePrice] = useState<number | null>(null);
  const [activeTab, setActiveTab] = useState<Tab>('Overview');

  const { data: stockDetail, isLoading, refetch } = useQuery<StockDetail>({
    queryKey: ['stock', 'detail', symbol],
    queryFn: () =>
      stockRepository.getDetail(symbol as string, {
        includeAnalysis: true,
        includeRecommendation: true,
        includeHistory: true,
        historyPeriod: '1mo',
      }),
    enabled: !!symbol,
  });

  const { data: financialsData } = useQuery<FinancialsData>({
    queryKey: ['financials', symbol],
    queryFn: () => financialsRepository.getFinancials(symbol as string),
    enabled: !!symbol,
    staleTime: 60 * 60 * 1000, // 1 hour
    retry: 1,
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

        // Subscribe to stock updates
        client.on('price_update', (data: any) => {
          if (data.symbol === symbol) {
            setRealTimePrice(data.data.price);
            toast.success(`Price updated: $${data.data.price}`, { duration: 2000 });
          }
        });

        client.on('analysis_update', (data: any) => {
          if (data.symbol === symbol) {
            toast.success('New analysis completed!', { duration: 3000 });
            refetch();
          }
        });

        client.on('recommendation_update', (data: any) => {
          if (data.symbol === symbol) {
            toast.success('New recommendation available!', { duration: 3000 });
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

  if (isLoading) {
    return (
      <MainLayout>
        <div className="flex items-center justify-center min-h-screen">
          <div className="text-center">
            <div className="inline-block animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
            <p className="mt-4 text-gray-500">Loading stock details...</p>
          </div>
        </div>
      </MainLayout>
    );
  }

  if (!stockDetail) {
    return (
      <MainLayout>
        <div className="text-center py-12">
          <p className="text-gray-500">Stock not found</p>
          <Button onClick={() => router.push('/stocks')} className="mt-4">
            Back to Search
          </Button>
        </div>
      </MainLayout>
    );
  }

  const currentPrice = realTimePrice || stockDetail.currentPrice.price;
  const priceChange = stockDetail.priceChange24h || 0;
  const priceChangePercent = stockDetail.priceChangePercent24h || 0;
  const isPositive = priceChange >= 0;

  // Format historical data for chart
  const chartData =
    stockDetail.historicalPrices?.map((price) => ({
      date: new Date(price.timestamp).toLocaleDateString(),
      price: price.price,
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
          <Button onClick={() => router.push('/stocks')} variant="secondary" size="sm" className="mb-4">
            ← Back to Search
          </Button>
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold text-gray-900">
                {stockDetail.symbol} - {stockDetail.name}
              </h1>
              <p className="mt-1 text-sm text-gray-500">
                {stockDetail.exchange} • {stockDetail.sector}
              </p>
            </div>
            <div className="flex items-center space-x-2">
              {wsClient?.isConnected && (
                <span className="flex items-center text-sm text-success-600">
                  <span className="w-2 h-2 bg-success-500 rounded-full mr-2 animate-pulse"></span>
                  Live
                </span>
              )}
            </div>
          </div>
        </div>

        {/* Tab Navigation */}
        <TabNav
          tabs={[...TABS]}
          activeTab={activeTab}
          onTabChange={(t) => setActiveTab(t as Tab)}
        />

        {/* Overview Tab */}
        {activeTab === 'Overview' && (
          <div>
            {/* Real-time Price Section */}
            <div className="bg-white shadow rounded-lg p-6 mb-6">
              <div className="flex items-baseline justify-between">
                <div>
                  <p className="text-sm text-gray-500">Current Price</p>
                  <p className="text-4xl font-bold text-gray-900 mt-1">${currentPrice.toFixed(2)}</p>
                </div>
                <div className="text-right">
                  <p
                    className={`text-2xl font-semibold ${isPositive ? 'text-success-600' : 'text-danger-600'}`}
                  >
                    {isPositive ? '+' : ''}
                    {priceChange.toFixed(2)} ({isPositive ? '+' : ''}
                    {priceChangePercent.toFixed(2)}%)
                  </p>
                  <p className="text-sm text-gray-500 mt-1">24h change</p>
                </div>
              </div>
              <div className="grid grid-cols-4 gap-4 mt-6 pt-6 border-t">
                <div>
                  <p className="text-sm text-gray-500">Volume</p>
                  <p className="text-lg font-semibold text-gray-900">
                    {stockDetail.currentPrice.volume.toLocaleString()}
                  </p>
                </div>
                <div>
                  <p className="text-sm text-gray-500">High</p>
                  <p className="text-lg font-semibold text-gray-900">
                    ${stockDetail.currentPrice.highPrice?.toFixed(2) || 'N/A'}
                  </p>
                </div>
                <div>
                  <p className="text-sm text-gray-500">Low</p>
                  <p className="text-lg font-semibold text-gray-900">
                    ${stockDetail.currentPrice.lowPrice?.toFixed(2) || 'N/A'}
                  </p>
                </div>
                <div>
                  <p className="text-sm text-gray-500">Open</p>
                  <p className="text-lg font-semibold text-gray-900">
                    ${stockDetail.currentPrice.openPrice?.toFixed(2) || 'N/A'}
                  </p>
                </div>
              </div>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              {/* Price Chart */}
              <div className="bg-white shadow rounded-lg p-6">
                <h2 className="text-xl font-semibold text-gray-900 mb-4">Price History (1 Month)</h2>
                {chartData.length > 0 ? (
                  <ResponsiveContainer width="100%" height={300}>
                    <LineChart data={chartData}>
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis dataKey="date" />
                      <YAxis />
                      <Tooltip />
                      <Line type="monotone" dataKey="price" stroke="#0ea5e9" strokeWidth={2} />
                    </LineChart>
                  </ResponsiveContainer>
                ) : (
                  <p className="text-gray-500 text-center py-8">No historical data available</p>
                )}
              </div>

              {/* Latest Recommendation */}
              <div className="bg-white shadow rounded-lg p-6">
                <h2 className="text-xl font-semibold text-gray-900 mb-4">Latest Recommendation</h2>
                {stockDetail.latestRecommendation ? (
                  <div>
                    <div className="flex items-center justify-between mb-4">
                      <span
                        className={`px-3 py-1 rounded-full text-sm font-semibold ${
                          stockDetail.latestRecommendation.recommendationType === 'buy' ||
                          stockDetail.latestRecommendation.recommendationType === 'strong_buy'
                            ? 'bg-success-100 text-success-800'
                            : stockDetail.latestRecommendation.recommendationType === 'sell' ||
                              stockDetail.latestRecommendation.recommendationType === 'strong_sell'
                            ? 'bg-danger-100 text-danger-800'
                            : 'bg-yellow-100 text-yellow-800'
                        }`}
                      >
                        {stockDetail.latestRecommendation.recommendationType.replace('_', ' ').toUpperCase()}
                      </span>
                      <span className="text-2xl font-bold text-gray-900">
                        {stockDetail.latestRecommendation.score.toFixed(1)}
                      </span>
                    </div>
                    <p className="text-sm text-gray-600 mb-2">
                      Confidence: {(stockDetail.latestRecommendation.confidence * 100).toFixed(1)}%
                    </p>
                    <p className="text-gray-700">{stockDetail.latestRecommendation.reasoning}</p>
                    <p className="text-xs text-gray-500 mt-4">
                      Updated: {new Date(stockDetail.latestRecommendation.createdAt).toLocaleString()}
                    </p>
                  </div>
                ) : (
                  <p className="text-gray-500">No recommendation available. Run an analysis to get recommendations.</p>
                )}
              </div>
            </div>
          </div>
        )}

        {/* Fundamentals Tab */}
        {activeTab === 'Fundamentals' && (
          <div>
            {financialsData ? (
              <div className="bg-gray-800 rounded-xl p-5">
                <h3 className="text-sm font-semibold text-gray-300 uppercase tracking-wider mb-4">
                  Fundamental Analysis
                </h3>
                <div className="flex flex-col gap-4">
                  {financialsData.dcf && <DCFValuation dcf={financialsData.dcf} />}
                  <FinancialStatements statements={financialsData.statements} />
                </div>
              </div>
            ) : (
              <p className="text-gray-500">No fundamentals data available.</p>
            )}
          </div>
        )}

        {/* Sentiment Tab */}
        {activeTab === 'Sentiment' && (
          <div>
            <p className="text-gray-500">Sentiment analysis coming soon.</p>
          </div>
        )}

        {/* Analysis Tab */}
        {activeTab === 'Analysis' && (
          <div>
            {/* Latest Analysis */}
            <div className="bg-white shadow rounded-lg p-6 mb-6">
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-xl font-semibold text-gray-900">Latest Analysis</h2>
                <Button
                  onClick={() => router.push(`/analysis/create?stock=${symbol}`)}
                  variant="primary"
                  size="sm"
                >
                  Run New Analysis
                </Button>
              </div>
              {stockDetail.latestAnalysis ? (
                <div>
                  <div className="flex items-center space-x-4 mb-4">
                    <span className="px-3 py-1 bg-primary-100 text-primary-800 rounded-full text-sm font-medium">
                      {stockDetail.latestAnalysis.analysisType}
                    </span>
                    <span className="px-3 py-1 bg-gray-100 text-gray-800 rounded-full text-sm font-medium">
                      {stockDetail.latestAnalysis.status}
                    </span>
                    {stockDetail.latestAnalysis.confidence && (
                      <span className="text-sm text-gray-600">
                        Confidence: {(stockDetail.latestAnalysis.confidence * 100).toFixed(1)}%
                      </span>
                    )}
                  </div>
                  {stockDetail.latestAnalysis.result && (
                    <div className="bg-gray-50 rounded-lg p-4">
                      <pre className="text-sm text-gray-700 whitespace-pre-wrap">
                        {JSON.stringify(stockDetail.latestAnalysis.result, null, 2)}
                      </pre>
                    </div>
                  )}
                  <p className="text-xs text-gray-500 mt-4">
                    Created: {new Date(stockDetail.latestAnalysis.createdAt).toLocaleString()}
                    {stockDetail.latestAnalysis.completedAt &&
                      ` • Completed: ${new Date(stockDetail.latestAnalysis.completedAt).toLocaleString()}`}
                  </p>
                </div>
              ) : (
                <div className="text-center py-8">
                  <p className="text-gray-500 mb-4">No analysis available yet.</p>
                  <Button
                    onClick={() => router.push(`/analysis/create?stock=${symbol}`)}
                    variant="primary"
                  >
                    Run First Analysis
                  </Button>
                </div>
              )}
            </div>

            {/* Analysis History */}
            {stockDetail.allAnalyses.length > 0 && (
              <div className="bg-white shadow rounded-lg p-6">
                <h2 className="text-xl font-semibold text-gray-900 mb-4">Analysis History</h2>
                <div className="space-y-4">
                  {stockDetail.allAnalyses.map((analysis) => (
                    <div key={analysis.id} className="border-b pb-4 last:border-b-0">
                      <div className="flex items-center justify-between">
                        <div>
                          <span className="px-2 py-1 bg-primary-100 text-primary-800 rounded text-xs font-medium mr-2">
                            {analysis.analysisType}
                          </span>
                          <span className="px-2 py-1 bg-gray-100 text-gray-800 rounded text-xs font-medium">
                            {analysis.status}
                          </span>
                        </div>
                        <span className="text-xs text-gray-500">
                          {new Date(analysis.createdAt).toLocaleString()}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </MainLayout>
  );
}
