/**
 * Stock Search Page - Premium UI Design
 * Clean Architecture - Presentation Layer
 */
import { useState, useEffect } from 'react';
import { useRouter } from 'next/router';
import MainLayout from '@/presentation/layouts/MainLayout';
import { useAuth } from '@/presentation/hooks/useAuth';
import { Stock } from '@/domain/entities/Stock';
import { StockRepository } from '@/infrastructure/repositories/StockRepository';
import { ApiClient } from '@/infrastructure/clients/ApiClient';
import { AuthService } from '@/infrastructure/services/AuthService';
import { useQuery } from '@tanstack/react-query';
import { useDebounce } from '@/presentation/hooks/useDebounce';

// Initialize services
const authService = new AuthService();
const apiClient = new ApiClient(
  process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000',
  authService
);
const stockRepository = new StockRepository(apiClient);

// Popular stock suggestions for quick access
const TRENDING_SEARCHES = [
  { symbol: 'AAPL', name: 'Apple Inc.', icon: '🍎' },
  { symbol: 'MSFT', name: 'Microsoft', icon: '💻' },
  { symbol: 'GOOGL', name: 'Alphabet', icon: '🔍' },
  { symbol: 'AMZN', name: 'Amazon', icon: '📦' },
  { symbol: 'TSLA', name: 'Tesla', icon: '⚡' },
  { symbol: 'NVDA', name: 'NVIDIA', icon: '🎮' },
  { symbol: 'META', name: 'Meta', icon: '👥' },
  { symbol: 'NFLX', name: 'Netflix', icon: '🎬' },
];

const SECTOR_CATEGORIES = [
  { name: 'Technology', icon: '💻', color: 'from-blue-500 to-cyan-500' },
  { name: 'Healthcare', icon: '🏥', color: 'from-emerald-500 to-teal-500' },
  { name: 'Finance', icon: '🏦', color: 'from-amber-500 to-orange-500' },
  { name: 'Energy', icon: '⚡', color: 'from-yellow-500 to-red-500' },
  { name: 'Consumer', icon: '🛒', color: 'from-pink-500 to-rose-500' },
  { name: 'Industrial', icon: '🏭', color: 'from-slate-500 to-zinc-500' },
];

export default function StocksPage() {
  useAuth('/login');
  const router = useRouter();
  const [query, setQuery] = useState('');
  const [isOpen, setIsOpen] = useState(false);
  const [selectedIndex, setSelectedIndex] = useState(-1);
  const [recentSearches, setRecentSearches] = useState<string[]>([]);
  const debouncedQuery = useDebounce(query, 300);

  // Load recent searches from localStorage
  useEffect(() => {
    const saved = localStorage.getItem('recentStockSearches');
    if (saved) {
      setRecentSearches(JSON.parse(saved));
    }
  }, []);

  // Search query
  const { data: stocks, isLoading } = useQuery<Stock[]>({
    queryKey: ['stocks', 'search', debouncedQuery],
    queryFn: async () => {
      if (!debouncedQuery || debouncedQuery.length < 1) return [];
      const response = await stockRepository.search(debouncedQuery, 10);
      return response;
    },
    enabled: debouncedQuery.length >= 1,
  });

  useEffect(() => {
    setIsOpen(query.length > 0);
  }, [query]);

  const handleStockSelect = (symbol: string, name?: string) => {
    // Save to recent searches
    const updated = [symbol, ...recentSearches.filter(s => s !== symbol)].slice(0, 5);
    setRecentSearches(updated);
    localStorage.setItem('recentStockSearches', JSON.stringify(updated));
    
    setQuery('');
    setIsOpen(false);
    router.push(`/stocks/${symbol}`);
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (!stocks || stocks.length === 0) return;

    switch (e.key) {
      case 'ArrowDown':
        e.preventDefault();
        setSelectedIndex((prev) => (prev < stocks.length - 1 ? prev + 1 : prev));
        break;
      case 'ArrowUp':
        e.preventDefault();
        setSelectedIndex((prev) => (prev > 0 ? prev - 1 : -1));
        break;
      case 'Enter':
        e.preventDefault();
        if (selectedIndex >= 0 && stocks[selectedIndex]) {
          handleStockSelect(stocks[selectedIndex].symbol, stocks[selectedIndex].name);
        } else if (query.length > 0) {
          handleStockSelect(query.toUpperCase());
        }
        break;
      case 'Escape':
        setIsOpen(false);
        setSelectedIndex(-1);
        break;
    }
  };

  return (
    <MainLayout>
      <div className="min-h-[calc(100vh-200px)]">
        {/* Hero Section with Search */}
        <div className="relative bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900 rounded-3xl mx-4 mt-4 mb-8" style={{ overflow: 'visible' }}>
          {/* Background Pattern */}
          <div className="absolute inset-0 opacity-10">
            <div className="absolute inset-0" style={{
              backgroundImage: `url("data:image/svg+xml,%3Csvg width='60' height='60' viewBox='0 0 60 60' xmlns='http://www.w3.org/2000/svg'%3E%3Cg fill='none' fill-rule='evenodd'%3E%3Cg fill='%239C92AC' fill-opacity='0.4'%3E%3Cpath d='M36 34v-4h-2v4h-4v2h4v4h2v-4h4v-2h-4zm0-30V0h-2v4h-4v2h4v4h2V6h4V4h-4zM6 34v-4H4v4H0v2h4v4h2v-4h4v-2H6zM6 4V0H4v4H0v2h4v4h2V6h4V4H6z'/%3E%3C/g%3E%3C/g%3E%3C/svg%3E")`,
            }} />
          </div>
          
          {/* Gradient Orbs */}
          <div className="absolute -top-24 -right-24 w-96 h-96 bg-gradient-to-br from-emerald-500/20 to-cyan-500/20 rounded-full blur-3xl" />
          <div className="absolute -bottom-24 -left-24 w-96 h-96 bg-gradient-to-tr from-violet-500/20 to-fuchsia-500/20 rounded-full blur-3xl" />
          
          <div className="relative px-8 py-16 text-center">
            <div className="inline-flex items-center px-4 py-2 bg-emerald-500/10 border border-emerald-500/20 rounded-full text-emerald-400 text-sm mb-6">
              <span className="w-2 h-2 bg-emerald-400 rounded-full animate-pulse mr-2" />
              Real-time market data
            </div>
            
            <h1 className="text-4xl md:text-5xl font-bold text-white mb-4">
              Search <span className="bg-gradient-to-r from-emerald-400 to-cyan-400 bg-clip-text text-transparent">Any Stock</span>
            </h1>
            <p className="text-lg text-slate-400 mb-8 max-w-2xl mx-auto">
              Access real-time data, AI-powered analysis, and smart recommendations for thousands of stocks worldwide
            </p>

            {/* Search Box */}
            <div className="max-w-2xl mx-auto relative" style={{ zIndex: 1 }}>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-5 flex items-center pointer-events-none">
                  <svg className="h-6 w-6 text-slate-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
                  </svg>
                </div>
                <input
                  type="text"
                  value={query}
                  onChange={(e) => {
                    setQuery(e.target.value);
                    setSelectedIndex(-1);
                  }}
                  onKeyDown={handleKeyDown}
                  onFocus={() => setIsOpen(query.length > 0)}
                  placeholder="Search by symbol or company name (e.g., AAPL, Microsoft)..."
                  className="w-full pl-14 pr-14 py-5 bg-white/10 backdrop-blur-xl border border-white/10 rounded-2xl text-white placeholder-slate-400 text-lg focus:outline-none focus:ring-2 focus:ring-emerald-500/50 focus:border-emerald-500/50 transition-all"
                />
                {isLoading && (
                  <div className="absolute inset-y-0 right-0 pr-5 flex items-center">
                    <div className="animate-spin rounded-full h-6 w-6 border-2 border-emerald-500 border-t-transparent" />
                  </div>
                )}
                {!isLoading && query && (
                  <button
                    onClick={() => {
                      setQuery('');
                      setIsOpen(false);
                    }}
                    className="absolute inset-y-0 right-0 pr-5 flex items-center text-slate-400 hover:text-white transition-colors"
                  >
                    <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                    </svg>
                  </button>
                )}
              </div>

              {/* Autocomplete Dropdown */}
              {isOpen && (
                <div 
                  className="absolute z-[9999] w-full mt-2 bg-slate-800/95 backdrop-blur-xl border border-slate-700 rounded-2xl shadow-2xl shadow-black/20"
                  style={{
                    position: 'absolute',
                    top: '100%',
                    left: 0,
                    right: 0,
                    maxHeight: '400px',
                    overflowY: 'auto',
                    overflowX: 'hidden',
                  }}
                >
                  {stocks && stocks.length > 0 ? (
                    <div className="py-1">
                      {stocks.map((stock, index) => (
                        <div
                          key={`${stock.symbol}-${index}`}
                          onClick={() => handleStockSelect(stock.symbol, stock.name)}
                          className={`px-5 py-4 cursor-pointer transition-all ${
                            index === selectedIndex 
                              ? 'bg-emerald-500/20 border-l-2 border-emerald-500' 
                              : 'hover:bg-slate-700/50 border-l-2 border-transparent'
                          }`}
                        >
                          <div className="flex items-center justify-between">
                            <div className="flex items-center space-x-4 flex-1 min-w-0">
                              <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-slate-700 to-slate-600 flex items-center justify-center flex-shrink-0">
                                <span className="text-lg font-bold text-white">{stock.symbol.slice(0, 2)}</span>
                              </div>
                              <div className="flex-1 min-w-0">
                                <div className="font-semibold text-white text-lg truncate">{stock.symbol}</div>
                                <div className="text-sm text-slate-400 truncate">{stock.name}</div>
                              </div>
                            </div>
                            <div className="text-right flex-shrink-0 ml-4">
                              {stock.exchange && (
                                <div className="text-xs text-slate-500 bg-slate-700/50 px-2 py-1 rounded-lg whitespace-nowrap">{stock.exchange}</div>
                              )}
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : query.length > 0 && !isLoading ? (
                    <div className="px-5 py-8 text-center">
                      <div className="text-4xl mb-3">🔍</div>
                      <div className="text-slate-400">No stocks found for "{query}"</div>
                      <div className="text-sm text-slate-500 mt-2">Try a different symbol or company name</div>
                    </div>
                  ) : null}
                </div>
              )}
            </div>

            {/* Quick Stats */}
            <div className="flex justify-center items-center space-x-8 mt-8 text-sm">
              <div className="flex items-center text-slate-400">
                <svg className="w-5 h-5 mr-2 text-emerald-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6" />
                </svg>
                <span>10,000+ Stocks</span>
              </div>
              <div className="flex items-center text-slate-400">
                <svg className="w-5 h-5 mr-2 text-cyan-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" />
                </svg>
                <span>AI Analysis</span>
              </div>
              <div className="flex items-center text-slate-400">
                <svg className="w-5 h-5 mr-2 text-violet-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                <span>Real-time Data</span>
              </div>
            </div>
          </div>
        </div>

        {/* Recent Searches */}
        {recentSearches.length > 0 && (
          <div className="px-4 mb-8">
            <h2 className="text-lg font-semibold text-gray-900 mb-4 flex items-center">
              <svg className="w-5 h-5 mr-2 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              Recent Searches
            </h2>
            <div className="flex flex-wrap gap-2">
              {recentSearches.map((symbol) => (
                <button
                  key={symbol}
                  onClick={() => handleStockSelect(symbol)}
                  className="px-4 py-2 bg-white border border-gray-200 rounded-xl text-sm font-medium text-gray-700 hover:bg-gray-50 hover:border-gray-300 transition-all shadow-sm"
                >
                  {symbol}
                </button>
              ))}
              <button
                onClick={() => {
                  setRecentSearches([]);
                  localStorage.removeItem('recentStockSearches');
                }}
                className="px-4 py-2 text-sm text-gray-400 hover:text-gray-600 transition-colors"
              >
                Clear
              </button>
            </div>
          </div>
        )}

        {/* Trending Stocks */}
        <div className="px-4 mb-8">
          <h2 className="text-lg font-semibold text-gray-900 mb-4 flex items-center">
            <svg className="w-5 h-5 mr-2 text-amber-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17.657 18.657A8 8 0 016.343 7.343S7 9 9 10c0-2 .5-5 2.986-7C14 5 16.09 5.777 17.656 7.343A7.975 7.975 0 0120 13a7.975 7.975 0 01-2.343 5.657z" />
            </svg>
            Trending Stocks
          </h2>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {TRENDING_SEARCHES.map((stock) => (
              <button
                key={stock.symbol}
                onClick={() => handleStockSelect(stock.symbol, stock.name)}
                className="group relative p-4 bg-white border border-gray-200 rounded-2xl hover:border-emerald-300 hover:shadow-lg hover:shadow-emerald-500/10 transition-all text-left overflow-hidden"
              >
                <div className="absolute top-0 right-0 w-24 h-24 bg-gradient-to-br from-emerald-500/5 to-cyan-500/5 rounded-full -translate-y-8 translate-x-8 group-hover:scale-150 transition-transform duration-500" />
                <div className="relative">
                  <div className="text-2xl mb-2">{stock.icon}</div>
                  <div className="font-bold text-gray-900 text-lg">{stock.symbol}</div>
                  <div className="text-sm text-gray-500 truncate">{stock.name}</div>
                </div>
              </button>
            ))}
          </div>
        </div>

        {/* Explore by Sector */}
        <div className="px-4 mb-8">
          <h2 className="text-lg font-semibold text-gray-900 mb-4 flex items-center">
            <svg className="w-5 h-5 mr-2 text-violet-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2V6zM14 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2V6zM4 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2v-2zM14 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2v-2z" />
            </svg>
            Explore by Sector
          </h2>
          <div className="grid grid-cols-3 md:grid-cols-6 gap-3">
            {SECTOR_CATEGORIES.map((sector) => (
              <button
                key={sector.name}
                onClick={() => {
                  setQuery(sector.name);
                  setIsOpen(true);
                }}
                className={`group p-4 rounded-2xl bg-gradient-to-br ${sector.color} text-white text-center hover:scale-105 transition-transform shadow-lg`}
              >
                <div className="text-3xl mb-2">{sector.icon}</div>
                <div className="text-sm font-medium opacity-90">{sector.name}</div>
              </button>
            ))}
          </div>
        </div>

        {/* How It Works */}
        <div className="px-4 mb-8">
          <div className="bg-gradient-to-br from-slate-50 to-slate-100 rounded-3xl p-8">
            <h2 className="text-xl font-bold text-gray-900 mb-6 text-center">How It Works</h2>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              <div className="text-center">
                <div className="w-16 h-16 mx-auto mb-4 bg-gradient-to-br from-emerald-500 to-cyan-500 rounded-2xl flex items-center justify-center text-white text-2xl shadow-lg shadow-emerald-500/30">
                  1
                </div>
                <h3 className="font-semibold text-gray-900 mb-2">Search Any Stock</h3>
                <p className="text-sm text-gray-500">Type any symbol or company name to find stocks from global markets</p>
              </div>
              <div className="text-center">
                <div className="w-16 h-16 mx-auto mb-4 bg-gradient-to-br from-violet-500 to-fuchsia-500 rounded-2xl flex items-center justify-center text-white text-2xl shadow-lg shadow-violet-500/30">
                  2
                </div>
                <h3 className="font-semibold text-gray-900 mb-2">Get AI Analysis</h3>
                <p className="text-sm text-gray-500">Our AI automatically analyzes the stock when you view its details</p>
              </div>
              <div className="text-center">
                <div className="w-16 h-16 mx-auto mb-4 bg-gradient-to-br from-amber-500 to-orange-500 rounded-2xl flex items-center justify-center text-white text-2xl shadow-lg shadow-amber-500/30">
                  3
                </div>
                <h3 className="font-semibold text-gray-900 mb-2">Make Decisions</h3>
                <p className="text-sm text-gray-500">Get smart BUY/HOLD/SELL recommendations based on analysis</p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </MainLayout>
  );
}
