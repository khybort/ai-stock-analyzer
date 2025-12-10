/**
 * Dynamic Investor Portfolio Page
 * Fetches real SEC 13F holdings for any institutional investor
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
  cusip?: string;
  weightPercent: number;
  shares?: number;
  value?: number;
  currentPrice?: number;
  dailyChangePercent?: number;
  sector?: string;
}

interface Portfolio {
  id: number;
  name: string;
  manager: string;
  description: string;
  strategy: string;
  holdingsCount: number;
  holdings: Holding[];
  dailyReturnPercent?: number;
  filingDate?: string;
  dataSource: string;
  lastUpdated: string;
}

function transformHolding(data: any): Holding {
  return {
    symbol: data.symbol,
    name: data.name,
    cusip: data.cusip,
    weightPercent: parseFloat(data.weight_percent),
    shares: data.shares,
    value: data.value,
    currentPrice: data.current_price ? parseFloat(data.current_price) : undefined,
    dailyChangePercent: data.daily_change_percent ? parseFloat(data.daily_change_percent) : undefined,
    sector: data.sector,
  };
}

function transformPortfolio(data: any): Portfolio {
  return {
    id: data.id,
    name: data.name,
    manager: data.manager,
    description: data.description,
    strategy: data.strategy,
    holdingsCount: data.holdings_count,
    holdings: (data.holdings || []).map(transformHolding),
    dailyReturnPercent: data.daily_return_percent ? parseFloat(data.daily_return_percent) : undefined,
    filingDate: data.filing_date,
    dataSource: data.data_source,
    lastUpdated: data.last_updated,
  };
}

export default function InvestorPortfolioPage() {
  useAuth('/login');
  const router = useRouter();
  const { cik } = router.query;

  // Fetch portfolio by CIK
  const { data: portfolio, isLoading, error } = useQuery<Portfolio>({
    queryKey: ['investor-portfolio', cik],
    queryFn: async () => {
      const response = await apiClient.instance.get(`/portfolios/investor/${cik}`);
      return transformPortfolio(response.data);
    },
    enabled: !!cik,
    staleTime: 300000, // 5 minutes
  });

  const formatCurrency = (value: number) => {
    if (value >= 1e9) return `$${(value / 1e9).toFixed(2)}B`;
    if (value >= 1e6) return `$${(value / 1e6).toFixed(2)}M`;
    return new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' }).format(value);
  };

  const formatNumber = (value: number) => {
    return new Intl.NumberFormat('en-US').format(value);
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
            <h2 className="text-2xl font-bold text-white mb-2">Portfolio Not Found</h2>
            <p className="text-slate-400 mb-6">
              Unable to find 13F holdings for CIK: {cik}
            </p>
            <Button onClick={() => router.push('/famous-portfolios')} variant="primary">
              Back to Portfolios
            </Button>
          </div>
        </div>
      </MainLayout>
    );
  }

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
          <div className="bg-gradient-to-r from-indigo-600 to-purple-600 rounded-xl p-6 mb-8">
            <div className="flex items-center justify-between flex-wrap gap-4">
              <div>
                <h1 className="text-3xl font-bold text-white">{portfolio.name}</h1>
                <p className="text-white/80 text-lg">{portfolio.manager}</p>
                <p className="text-white/60 text-sm mt-1">{portfolio.description}</p>
              </div>
              <div className="text-right">
                {portfolio.dailyReturnPercent !== undefined && (
                  <div>
                    <p className={`text-4xl font-bold ${portfolio.dailyReturnPercent >= 0 ? 'text-emerald-300' : 'text-red-300'}`}>
                      {portfolio.dailyReturnPercent >= 0 ? '+' : ''}{portfolio.dailyReturnPercent.toFixed(2)}%
                    </p>
                    <p className="text-white/70 text-sm">Today's Return</p>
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
              <p className="text-slate-400 text-sm">Strategy</p>
              <p className="text-lg font-semibold text-white">{portfolio.strategy}</p>
            </div>
            <div className="bg-slate-800/50 rounded-xl p-4 border border-slate-700/50">
              <p className="text-slate-400 text-sm">Filing Date</p>
              <p className="text-lg font-semibold text-white">{portfolio.filingDate || 'N/A'}</p>
            </div>
            <div className="bg-slate-800/50 rounded-xl p-4 border border-slate-700/50">
              <p className="text-slate-400 text-sm">Data Source</p>
              <p className="text-lg font-semibold text-white">{portfolio.dataSource}</p>
            </div>
          </div>

          {/* Holdings Table */}
          <div className="bg-slate-800/50 rounded-xl border border-slate-700/50 overflow-hidden">
            <div className="p-4 border-b border-slate-700/50">
              <h2 className="text-lg font-semibold text-white">Top Holdings</h2>
            </div>

            {/* Table Header */}
            <div className="hidden md:grid grid-cols-6 gap-4 px-4 py-3 bg-slate-700/30 text-sm text-slate-400 font-medium">
              <div>Stock</div>
              <div className="text-right">Weight</div>
              <div className="text-right">Shares</div>
              <div className="text-right">Value</div>
              <div className="text-right">Price</div>
              <div className="text-right">Change</div>
            </div>

            {/* Holdings List */}
            <div className="divide-y divide-slate-700/50">
              {portfolio.holdings.map((holding, idx) => (
                <div
                  key={idx}
                  onClick={() => holding.symbol && router.push(`/stocks/${holding.symbol}`)}
                  className={`grid grid-cols-2 md:grid-cols-6 gap-4 px-4 py-4 hover:bg-slate-700/30 transition-colors ${holding.symbol ? 'cursor-pointer' : ''}`}
                >
                  <div className="col-span-2 md:col-span-1">
                    <div className="flex items-center gap-3">
                      <div className="w-10 h-10 bg-slate-600 rounded-lg flex items-center justify-center text-white font-bold text-sm">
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
                    <p className="text-slate-500 text-xs md:hidden">Weight</p>
                  </div>

                  <div className="text-right">
                    <p className="text-white">{holding.shares ? formatNumber(holding.shares) : 'N/A'}</p>
                    <p className="text-slate-500 text-xs md:hidden">Shares</p>
                  </div>

                  <div className="text-right">
                    <p className="text-white">{holding.value ? formatCurrency(holding.value) : 'N/A'}</p>
                    <p className="text-slate-500 text-xs md:hidden">Value</p>
                  </div>

                  <div className="text-right">
                    <p className="text-white font-mono">
                      {holding.currentPrice ? `$${holding.currentPrice.toFixed(2)}` : 'N/A'}
                    </p>
                    <p className="text-slate-500 text-xs md:hidden">Price</p>
                  </div>

                  <div className="text-right">
                    {holding.dailyChangePercent !== undefined ? (
                      <p className={`font-medium ${holding.dailyChangePercent >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
                        {holding.dailyChangePercent >= 0 ? '+' : ''}{holding.dailyChangePercent.toFixed(2)}%
                      </p>
                    ) : (
                      <p className="text-slate-500">N/A</p>
                    )}
                    <p className="text-slate-500 text-xs md:hidden">Change</p>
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
