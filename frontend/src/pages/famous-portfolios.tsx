/**
 * Famous Portfolios Page - Real SEC 13F Data
 */
import { useState, useEffect } from 'react';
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

export default function FamousPortfoliosPage() {
  useAuth('/login');
  const router = useRouter();
  const [selectedPortfolio, setSelectedPortfolio] = useState<Portfolio | null>(null);
  const [searchQuery, setSearchQuery] = useState('');

  // Fetch famous portfolios
  const { data: portfolios, isLoading } = useQuery<Portfolio[]>({
    queryKey: ['famous-portfolios'],
    queryFn: async () => {
      const response = await apiClient.instance.get('/portfolios/famous');
      return response.data.map(transformPortfolio);
    },
    staleTime: 300000, // 5 minutes
  });

  // Search for investors with debouncing
  const [debouncedSearchQuery, setDebouncedSearchQuery] = useState('');
  
  useEffect(() => {
    const timer = setTimeout(() => {
      setDebouncedSearchQuery(searchQuery);
    }, 500);
    return () => clearTimeout(timer);
  }, [searchQuery]);
  
  const { data: searchResults, isLoading: searchLoading } = useQuery({
    queryKey: ['investor-search', debouncedSearchQuery],
    queryFn: async () => {
      if (!debouncedSearchQuery || debouncedSearchQuery.length < 2) return [];
      const response = await apiClient.instance.get(`/portfolios/search?q=${encodeURIComponent(debouncedSearchQuery)}`);
      return response.data;
    },
    enabled: debouncedSearchQuery.length >= 2,
    staleTime: 60000, // 1 minute
  });
  
  // Fetch portfolio by CIK when search result is selected
  const [selectedCIK, setSelectedCIK] = useState<string | null>(null);
  const { data: searchedPortfolio, isLoading: portfolioLoading } = useQuery({
    queryKey: ['portfolio', selectedCIK],
    queryFn: async () => {
      if (!selectedCIK) return null;
      const response = await apiClient.instance.get(`/portfolios/investor/${selectedCIK}`);
      return transformPortfolio(response.data);
    },
    enabled: !!selectedCIK,
  });

  const formatCurrency = (value: number) => {
    if (value >= 1e9) return `$${(value / 1e9).toFixed(2)}B`;
    if (value >= 1e6) return `$${(value / 1e6).toFixed(2)}M`;
    return new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' }).format(value);
  };

  const getStrategyColor = (strategy: string) => {
    switch (strategy.toLowerCase()) {
      case 'value investing': return 'from-blue-500 to-indigo-600';
      case 'growth/innovation': return 'from-purple-500 to-pink-600';
      case 'dividend growth': return 'from-emerald-500 to-teal-600';
      case 'market index': return 'from-slate-500 to-slate-600';
      case 'etf': return 'from-amber-500 to-orange-600';
      default: return 'from-indigo-500 to-purple-600';
    }
  };

  const PortfolioCard = ({ portfolio }: { portfolio: Portfolio }) => (
    <div
      className="bg-slate-800/50 rounded-xl border border-slate-700/50 overflow-hidden hover:border-slate-600 transition-all cursor-pointer"
      onClick={() => setSelectedPortfolio(portfolio)}
    >
      <div className={`bg-gradient-to-r ${getStrategyColor(portfolio.strategy)} p-6`}>
        <div className="flex items-center justify-between">
          <div>
            <p className="text-white font-bold text-xl">{portfolio.name}</p>
            <p className="text-white/80 text-sm">{portfolio.manager}</p>
          </div>
          {portfolio.dailyReturnPercent !== undefined && (
            <div className="text-right">
              <p className={`text-2xl font-bold ${portfolio.dailyReturnPercent >= 0 ? 'text-white' : 'text-red-200'}`}>
                {portfolio.dailyReturnPercent >= 0 ? '+' : ''}{portfolio.dailyReturnPercent.toFixed(2)}%
              </p>
              <p className="text-white/70 text-xs">Today</p>
            </div>
          )}
        </div>
      </div>
      
      <div className="p-4">
        <p className="text-slate-400 text-sm mb-4 line-clamp-2">{portfolio.description}</p>
        
        <div className="flex items-center justify-between text-sm mb-4">
          <span className="px-2 py-1 bg-slate-700 rounded-full text-slate-300">
            {portfolio.strategy}
          </span>
          <span className="text-slate-500">
            {portfolio.holdingsCount} holdings
          </span>
        </div>

        {/* Top Holdings Preview */}
        <div className="space-y-2">
          {portfolio.holdings.slice(0, 3).map((holding, idx) => (
            <div key={idx} className="flex items-center justify-between text-sm">
              <span className="text-white">{holding.symbol || holding.name.substring(0, 10)}</span>
              <span className="text-slate-400">{holding.weightPercent.toFixed(1)}%</span>
            </div>
          ))}
        </div>

        <p className="text-xs text-slate-500 mt-4">
          Source: {portfolio.dataSource}
        </p>
      </div>
    </div>
  );

  return (
    <MainLayout>
      <div className="min-h-screen bg-gradient-to-b from-slate-900 via-slate-900 to-slate-800 py-8">
        <div className="max-w-7xl mx-auto px-4">
          {/* Header */}
          <div className="mb-8">
            <h1 className="text-3xl font-bold text-white">👑 Famous Portfolios</h1>
            <p className="text-slate-400 mt-1">Real holdings from SEC 13F filings and ETF data</p>
          </div>

          {/* Search */}
          <div className="bg-slate-800/50 rounded-xl p-6 border border-slate-700/50 mb-8">
            <h2 className="text-lg font-semibold text-white mb-4">🔍 Search Institutional Investors</h2>
            <div className="flex gap-4">
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search by name (e.g., Vanguard, BlackRock)..."
                className="flex-1 bg-slate-900 border border-slate-700 rounded-lg px-4 py-3 text-white focus:outline-none focus:border-indigo-500"
              />
            </div>
            
            {searchLoading && (
              <div className="mt-4">
                <Skeleton className="h-12 w-full bg-slate-700" />
              </div>
            )}
            
            {searchResults && searchResults.length > 0 && (
              <div className="mt-4 space-y-2 max-h-48 overflow-y-auto">
                {searchResults.map((result: any) => (
                  <div
                    key={result.cik}
                    className="flex items-center justify-between bg-slate-700/50 rounded-lg p-3 hover:bg-slate-700 transition-colors cursor-pointer"
                    onClick={() => router.push(`/portfolio/${result.cik}`)}
                  >
                    <div>
                      <p className="text-white font-medium">{result.name}</p>
                      <p className="text-slate-400 text-sm">CIK: {result.cik}</p>
                    </div>
                    <Button variant="secondary" size="sm">View</Button>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Portfolios Grid */}
          {isLoading ? (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {[1, 2, 3, 4, 5, 6].map((i) => (
                <Skeleton key={i} className="h-80 w-full bg-slate-800" />
              ))}
            </div>
          ) : portfolios && portfolios.length > 0 ? (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {portfolios.map((portfolio) => (
                <PortfolioCard key={portfolio.id} portfolio={portfolio} />
              ))}
            </div>
          ) : (
            <div className="bg-slate-800/50 rounded-xl p-12 text-center border border-slate-700/50">
              <div className="text-5xl mb-4">📊</div>
              <p className="text-slate-400">Loading portfolio data from SEC...</p>
            </div>
          )}
        </div>
      </div>

      {/* Portfolio Detail Modal */}
      {selectedPortfolio && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50 p-4">
          <div className="bg-slate-800 rounded-2xl max-w-4xl w-full max-h-[90vh] overflow-hidden border border-slate-700">
            {/* Header */}
            <div className={`bg-gradient-to-r ${getStrategyColor(selectedPortfolio.strategy)} p-6`}>
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="text-2xl font-bold text-white">{selectedPortfolio.name}</h2>
                  <p className="text-white/80">{selectedPortfolio.manager}</p>
                </div>
                <button
                  onClick={() => setSelectedPortfolio(null)}
                  className="text-white/80 hover:text-white text-2xl"
                >
                  ×
                </button>
              </div>
            </div>

            {/* Content */}
            <div className="p-6 overflow-y-auto max-h-[60vh]">
              <p className="text-slate-300 mb-6">{selectedPortfolio.description}</p>

              <div className="grid grid-cols-3 gap-4 mb-6">
                <div className="bg-slate-700/50 rounded-lg p-4 text-center">
                  <p className="text-2xl font-bold text-white">{selectedPortfolio.holdingsCount}</p>
                  <p className="text-slate-400 text-sm">Holdings</p>
                </div>
                <div className="bg-slate-700/50 rounded-lg p-4 text-center">
                  <p className={`text-2xl font-bold ${(selectedPortfolio.dailyReturnPercent || 0) >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
                    {(selectedPortfolio.dailyReturnPercent || 0) >= 0 ? '+' : ''}{(selectedPortfolio.dailyReturnPercent || 0).toFixed(2)}%
                  </p>
                  <p className="text-slate-400 text-sm">Daily Return</p>
                </div>
                <div className="bg-slate-700/50 rounded-lg p-4 text-center">
                  <p className="text-lg font-medium text-white">{selectedPortfolio.strategy}</p>
                  <p className="text-slate-400 text-sm">Strategy</p>
                </div>
              </div>

              <h3 className="text-lg font-semibold text-white mb-4">📊 Holdings</h3>
              <div className="space-y-2">
                {selectedPortfolio.holdings.map((holding, idx) => (
                  <div
                    key={idx}
                    className="flex items-center justify-between bg-slate-700/30 rounded-lg p-3 hover:bg-slate-700/50 transition-colors cursor-pointer"
                    onClick={() => {
                      if (holding.symbol) {
                        router.push(`/stocks/${holding.symbol}`);
                        setSelectedPortfolio(null);
                      }
                    }}
                  >
                    <div className="flex items-center gap-4">
                      <div className="w-10 h-10 bg-slate-600 rounded-lg flex items-center justify-center text-white font-bold">
                        {(holding.symbol || holding.name).substring(0, 2)}
                      </div>
                      <div>
                        <p className="text-white font-medium">
                          {holding.symbol || holding.name.substring(0, 20)}
                        </p>
                        <p className="text-slate-400 text-sm">{holding.name}</p>
                      </div>
                    </div>
                    <div className="text-right">
                      <p className="text-white font-medium">{holding.weightPercent.toFixed(2)}%</p>
                      {holding.currentPrice && (
                        <p className="text-slate-400 text-sm">{formatCurrency(holding.currentPrice)}</p>
                      )}
                      {holding.dailyChangePercent !== undefined && (
                        <p className={`text-xs ${holding.dailyChangePercent >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
                          {holding.dailyChangePercent >= 0 ? '+' : ''}{holding.dailyChangePercent.toFixed(2)}%
                        </p>
                      )}
                    </div>
                  </div>
                ))}
              </div>

              <div className="mt-6 pt-4 border-t border-slate-700">
                <p className="text-xs text-slate-500">
                  Data source: {selectedPortfolio.dataSource}
                  {selectedPortfolio.filingDate && ` • Filing date: ${selectedPortfolio.filingDate}`}
                  <br />
                  Last updated: {new Date(selectedPortfolio.lastUpdated).toLocaleString()}
                </p>
              </div>
            </div>
          </div>
        </div>
      )}
    </MainLayout>
  );
}

