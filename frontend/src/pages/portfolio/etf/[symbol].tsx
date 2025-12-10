/**
 * Dynamic ETF Holdings Page
 * Fetches real holdings for any ETF symbol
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

interface Holding {
  symbol?: string;
  name: string;
  weightPercent: number;
  currentPrice?: number;
  dailyChangePercent?: number;
  sector?: string;
}

interface ETFPortfolio {
  id: number;
  name: string;
  manager: string;
  description: string;
  strategy: string;
  holdingsCount: number;
  holdings: Holding[];
  dailyReturnPercent?: number;
  dataSource: string;
  lastUpdated: string;
}

function transformHolding(data: any): Holding {
  return {
    symbol: data.symbol,
    name: data.name,
    weightPercent: parseFloat(data.weight_percent),
    currentPrice: data.current_price ? parseFloat(data.current_price) : undefined,
    dailyChangePercent: data.daily_change_percent ? parseFloat(data.daily_change_percent) : undefined,
    sector: data.sector,
  };
}

function transformPortfolio(data: any): ETFPortfolio {
  return {
    id: data.id,
    name: data.name,
    manager: data.manager,
    description: data.description,
    strategy: data.strategy,
    holdingsCount: data.holdings_count,
    holdings: (data.holdings || []).map(transformHolding),
    dailyReturnPercent: data.daily_return_percent ? parseFloat(data.daily_return_percent) : undefined,
    dataSource: data.data_source,
    lastUpdated: data.last_updated,
  };
}

export default function ETFPortfolioPage() {
  useAuth('/login');
  const router = useRouter();
  const { symbol } = router.query;

  // Fetch ETF portfolio
  const { data: portfolio, isLoading, error } = useQuery<ETFPortfolio>({
    queryKey: ['etf-portfolio', symbol],
    queryFn: async () => {
      const response = await apiClient.instance.get(`/portfolios/etf/${symbol}`);
      return transformPortfolio(response.data);
    },
    enabled: !!symbol,
    staleTime: 300000, // 5 minutes
  });

  const formatCurrency = (value: number) => {
    if (value >= 1e9) return `$${(value / 1e9).toFixed(2)}B`;
    if (value >= 1e6) return `$${(value / 1e6).toFixed(2)}M`;
    return new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' }).format(value);
  };

  if (isLoading) {
    return (
      <MainLayout>
        <div className="min-h-screen bg-gradient-to-b from-slate-900 to-slate-800 py-8">
          <div className="max-w-6xl mx-auto px-4">
            <Skeleton className="h-10 w-64 bg-slate-800 mb-6" />
            <Skeleton className="h-32 w-full bg-slate-800 mb-6" />
            <div className="space-y-3">
              {[1, 2, 3, 4, 5].map((i) => (
                <Skeleton key={i} className="h-16 w-full bg-slate-800" />
              ))}
            </div>
          </div>
        </div>
      </MainLayout>
    );
  }

  if (error || !portfolio) {
    return (
      <MainLayout>
        <div className="min-h-screen bg-gradient-to-b from-slate-900 to-slate-800 flex items-center justify-center">
          <div className="text-center">
            <div className="text-6xl mb-4">404</div>
            <h2 className="text-2xl font-bold text-white mb-2">ETF Not Found</h2>
            <p className="text-slate-400 mb-6">
              Unable to find holdings for ETF: {symbol}
            </p>
            <Button onClick={() => router.push('/famous-portfolios')} variant="primary">
              Back to Portfolios
            </Button>
          </div>
        </div>
      </MainLayout>
    );
  }

  // Calculate sector breakdown
  const sectorBreakdown: Record<string, number> = {};
  portfolio.holdings.forEach(h => {
    if (h.sector) {
      sectorBreakdown[h.sector] = (sectorBreakdown[h.sector] || 0) + h.weightPercent;
    }
  });

  return (
    <MainLayout>
      <div className="min-h-screen bg-gradient-to-b from-slate-900 via-slate-900 to-slate-800 py-8">
        <div className="max-w-6xl mx-auto px-4">
          {/* Header */}
          <div className="flex items-center gap-4 mb-6">
            <button
              onClick={() => router.push('/famous-portfolios')}
              className="text-slate-400 hover:text-white transition-colors"
            >
              &larr; Back
            </button>
          </div>

          {/* Portfolio Header */}
          <div className="bg-gradient-to-r from-amber-600 to-orange-600 rounded-xl p-6 mb-8">
            <div className="flex items-center justify-between flex-wrap gap-4">
              <div>
                <div className="flex items-center gap-3 mb-2">
                  <h1 className="text-3xl font-bold text-white">{symbol}</h1>
                  <span className="px-3 py-1 bg-white/20 rounded-full text-white text-sm">ETF</span>
                </div>
                <p className="text-white/80 text-lg">{portfolio.name}</p>
                <p className="text-white/60 text-sm mt-1">{portfolio.description}</p>
              </div>
              <div className="text-right">
                {portfolio.dailyReturnPercent !== undefined && (
                  <div>
                    <p className={`text-4xl font-bold ${portfolio.dailyReturnPercent >= 0 ? 'text-emerald-300' : 'text-red-300'}`}>
                      {portfolio.dailyReturnPercent >= 0 ? '+' : ''}{portfolio.dailyReturnPercent.toFixed(2)}%
                    </p>
                    <p className="text-white/70 text-sm">Weighted Return</p>
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* Stats */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
            <div className="bg-slate-800/50 rounded-xl p-4 border border-slate-700/50">
              <p className="text-slate-400 text-sm">Holdings</p>
              <p className="text-2xl font-bold text-white">{portfolio.holdingsCount}</p>
            </div>
            <div className="bg-slate-800/50 rounded-xl p-4 border border-slate-700/50">
              <p className="text-slate-400 text-sm">Type</p>
              <p className="text-lg font-semibold text-white">{portfolio.strategy}</p>
            </div>
            <div className="bg-slate-800/50 rounded-xl p-4 border border-slate-700/50">
              <p className="text-slate-400 text-sm">Sectors</p>
              <p className="text-lg font-semibold text-white">{Object.keys(sectorBreakdown).length}</p>
            </div>
            <div className="bg-slate-800/50 rounded-xl p-4 border border-slate-700/50">
              <p className="text-slate-400 text-sm">Data Source</p>
              <p className="text-lg font-semibold text-white">{portfolio.dataSource}</p>
            </div>
          </div>

          {/* Sector Breakdown */}
          {Object.keys(sectorBreakdown).length > 0 && (
            <div className="bg-slate-800/50 rounded-xl p-6 border border-slate-700/50 mb-8">
              <h3 className="text-white font-semibold mb-4">Sector Breakdown</h3>
              <div className="flex flex-wrap gap-2">
                {Object.entries(sectorBreakdown)
                  .sort((a, b) => b[1] - a[1])
                  .map(([sector, weight]) => (
                    <span
                      key={sector}
                      className="px-3 py-1 bg-slate-700/50 rounded-full text-sm text-white"
                    >
                      {sector}: {weight.toFixed(1)}%
                    </span>
                  ))}
              </div>
            </div>
          )}

          {/* Holdings Table */}
          <div className="bg-slate-800/50 rounded-xl border border-slate-700/50 overflow-hidden">
            <div className="p-4 border-b border-slate-700/50">
              <h2 className="text-lg font-semibold text-white">Top Holdings</h2>
            </div>

            {/* Table Header */}
            <div className="hidden md:grid grid-cols-5 gap-4 px-4 py-3 bg-slate-700/30 text-sm text-slate-400 font-medium">
              <div>Stock</div>
              <div className="text-right">Weight</div>
              <div className="text-right">Price</div>
              <div className="text-right">Change</div>
              <div className="text-right">Sector</div>
            </div>

            {/* Holdings List */}
            <div className="divide-y divide-slate-700/50">
              {portfolio.holdings.map((holding, idx) => (
                <div
                  key={idx}
                  onClick={() => holding.symbol && router.push(`/stocks/${holding.symbol}`)}
                  className={`grid grid-cols-2 md:grid-cols-5 gap-4 px-4 py-4 hover:bg-slate-700/30 transition-colors ${holding.symbol ? 'cursor-pointer' : ''}`}
                >
                  <div className="col-span-2 md:col-span-1">
                    <div className="flex items-center gap-3">
                      <div className="w-10 h-10 bg-amber-600/30 rounded-lg flex items-center justify-center text-amber-400 font-bold text-sm">
                        {(holding.symbol || holding.name).substring(0, 2)}
                      </div>
                      <div>
                        <p className="text-white font-medium">
                          {holding.symbol || 'N/A'}
                        </p>
                        <p className="text-slate-400 text-sm truncate max-w-[200px]">{holding.name}</p>
                      </div>
                    </div>
                  </div>

                  <div className="text-right">
                    <p className="text-white font-medium">{holding.weightPercent.toFixed(2)}%</p>
                    <div className="w-full bg-slate-700 rounded-full h-1.5 mt-1">
                      <div
                        className="bg-amber-500 h-1.5 rounded-full"
                        style={{ width: `${Math.min(holding.weightPercent * 5, 100)}%` }}
                      />
                    </div>
                  </div>

                  <div className="text-right">
                    <p className="text-white font-mono">
                      {holding.currentPrice ? `$${holding.currentPrice.toFixed(2)}` : 'N/A'}
                    </p>
                  </div>

                  <div className="text-right">
                    {holding.dailyChangePercent !== undefined ? (
                      <p className={`font-medium ${holding.dailyChangePercent >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
                        {holding.dailyChangePercent >= 0 ? '+' : ''}{holding.dailyChangePercent.toFixed(2)}%
                      </p>
                    ) : (
                      <p className="text-slate-500">N/A</p>
                    )}
                  </div>

                  <div className="text-right">
                    <p className="text-slate-400 text-sm">{holding.sector || 'N/A'}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Footer */}
          <div className="mt-6 text-center text-slate-500 text-sm">
            <p>Last updated: {new Date(portfolio.lastUpdated).toLocaleString()}</p>
            <p className="mt-1">Data source: {portfolio.dataSource}</p>
          </div>
        </div>
      </div>
    </MainLayout>
  );
}
