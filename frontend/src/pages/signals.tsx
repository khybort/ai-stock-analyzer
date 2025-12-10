/**
 * Signals Page - AI Trading Signals
 * Comprehensive filtering, sorting, and export functionality
 */
import { useState, useMemo, useCallback } from 'react';
import { useRouter } from 'next/router';
import MainLayout from '@/presentation/layouts/MainLayout';
import { useAuth } from '@/presentation/hooks/useAuth';
import { useQuery } from '@tanstack/react-query';
import { ApiClient } from '@/infrastructure/clients/ApiClient';
import { AuthService } from '@/infrastructure/services/AuthService';
import Button from '@/presentation/components/common/Button';
import { notificationService } from '@/infrastructure/services/NotificationService';
import { Skeleton } from '@/presentation/components/common/Skeleton';

const authService = new AuthService();
const apiClient = new ApiClient(process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000', authService);

interface Signal {
  id: number;
  symbol: string;
  stockName: string;
  signalType: 'strong_buy' | 'buy' | 'hold' | 'sell' | 'strong_sell';
  strength: number;
  confidence: number;
  reasoning: string;
  riskLevel: string;
  potentialReturn: number;
  sector?: string;
  industry?: string;
  currentPrice?: number;
  priceTarget?: number;
  timeHorizon: string;
  createdAt: string;
}

const SIGNAL_TYPES = ['all', 'strong_buy', 'buy', 'hold', 'sell', 'strong_sell'] as const;
const RISK_LEVELS = ['all', 'low', 'medium', 'high'] as const;
const SORT_OPTIONS = [
  { value: 'strength-desc', label: 'Strength (High to Low)' },
  { value: 'strength-asc', label: 'Strength (Low to High)' },
  { value: 'confidence-desc', label: 'Confidence (High to Low)' },
  { value: 'potential-desc', label: 'Potential Return (High to Low)' },
  { value: 'date-desc', label: 'Newest First' },
  { value: 'date-asc', label: 'Oldest First' },
] as const;

const DATE_RANGES = [
  { value: 'all', label: 'All Time' },
  { value: 'today', label: 'Today' },
  { value: 'week', label: 'This Week' },
  { value: 'month', label: 'This Month' },
] as const;

function transformSignal(data: any, index: number): Signal {
  return {
    id: data.recommendation_id || data.id || index,
    symbol: data.stock_symbol || data.symbol,
    stockName: data.stock_name || data.symbol,
    signalType: data.signal_type || data.recommendation_type || 'hold',
    strength: data.strength || data.score || 5,
    confidence: parseFloat(data.confidence) || 0.5,
    reasoning: data.reasoning || '',
    riskLevel: data.risk_level || 'medium',
    potentialReturn: parseFloat(data.potential_return) || 0,
    sector: data.sector,
    industry: data.industry,
    currentPrice: data.current_price ? parseFloat(data.current_price) : undefined,
    priceTarget: data.price_target ? parseFloat(data.price_target) : undefined,
    timeHorizon: data.time_horizon || 'medium',
    createdAt: data.created_at || new Date().toISOString(),
  };
}

export default function SignalsPage() {
  useAuth('/login');
  const router = useRouter();

  // Filter state
  const [signalTypeFilter, setSignalTypeFilter] = useState<string>('all');
  const [riskFilter, setRiskFilter] = useState<string>('all');
  const [sectorFilter, setSectorFilter] = useState<string>('all');
  const [dateRange, setDateRange] = useState<string>('all');
  const [priceMin, setPriceMin] = useState<string>('');
  const [priceMax, setPriceMax] = useState<string>('');
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [sortBy, setSortBy] = useState<string>('strength-desc');
  const [showFilters, setShowFilters] = useState(false);

  // Auto-refresh
  const [autoRefresh, setAutoRefresh] = useState(true);
  const [lastRefresh, setLastRefresh] = useState<Date>(new Date());

  // Fetch all signals with filters
  const { data: signalsData, isLoading, refetch } = useQuery({
    queryKey: ['signals', 'all', signalTypeFilter, riskFilter, sectorFilter, dateRange, priceMin, priceMax, searchQuery, sortBy],
    queryFn: async () => {
      // Build query params
      const params = new URLSearchParams();
      params.append('limit', '100');
      
      if (signalTypeFilter !== 'all') {
        params.append('signal_type', signalTypeFilter);
      }
      if (riskFilter !== 'all') {
        params.append('risk_level', riskFilter);
      }
      if (sectorFilter !== 'all') {
        params.append('sector', sectorFilter);
      }
      if (priceMin) {
        params.append('min_price', priceMin);
      }
      if (priceMax) {
        params.append('max_price', priceMax);
      }
      if (dateRange !== 'all') {
        const now = new Date();
        if (dateRange === 'today') {
          const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
          params.append('date_from', today.toISOString());
        } else if (dateRange === 'week') {
          const weekAgo = new Date(now.getTime() - 7 * 24 * 60 * 60 * 1000);
          params.append('date_from', weekAgo.toISOString());
        } else if (dateRange === 'month') {
          const monthAgo = new Date(now.getTime() - 30 * 24 * 60 * 60 * 1000);
          params.append('date_from', monthAgo.toISOString());
        }
      }
      if (searchQuery) {
        params.append('search', searchQuery);
      }
      if (sortBy) {
        params.append('sort_by', sortBy);
      }
      
      const response = await apiClient.instance.get(`/portfolios/signals?${params.toString()}`);
      const data = response.data;

      // Combine and transform all signals
      const allSignals: Signal[] = [
        ...(data.strong_signals || []).map((s: any, i: number) => transformSignal(s, i)),
        ...(data.recent_signals || []).map((s: any, i: number) => transformSignal(s, i + 1000)),
      ];

      // Remove duplicates by symbol (keep first occurrence - stronger signal)
      const uniqueSignals = allSignals.reduce((acc: Signal[], curr) => {
        if (!acc.find(s => s.symbol === curr.symbol)) {
          acc.push(curr);
        }
        return acc;
      }, []);

      return {
        signals: uniqueSignals,
        totalSignals: data.total_signals || uniqueSignals.length,
      };
    },
    staleTime: 30000,
    refetchInterval: autoRefresh ? 60000 : false,
  });

  // Fetch urgent signals
  const { data: urgentSignals } = useQuery({
    queryKey: ['signals', 'urgent'],
    queryFn: async () => {
      try {
        const response = await apiClient.instance.get('/portfolios/signals/urgent');
        return response.data.map((s: any, i: number) => transformSignal(s, i));
      } catch {
        return [];
      }
    },
    refetchInterval: autoRefresh ? 30000 : false,
  });

  // Get unique sectors for filter
  const sectors = useMemo(() => {
    if (!signalsData?.signals) return ['all'];
    const uniqueSectors = [...new Set(signalsData.signals.map(s => s.sector).filter(Boolean))] as string[];
    return ['all', ...uniqueSectors.sort()];
  }, [signalsData?.signals]);

  // Filter and sort signals
  const filteredSignals = useMemo(() => {
    if (!signalsData?.signals) return [];

    let filtered = [...signalsData.signals];

    // Search filter
    if (searchQuery) {
      const query = searchQuery.toLowerCase();
      filtered = filtered.filter(s =>
        s.symbol.toLowerCase().includes(query) ||
        s.stockName.toLowerCase().includes(query) ||
        s.sector?.toLowerCase().includes(query) ||
        s.industry?.toLowerCase().includes(query)
      );
    }

    // Signal type filter
    if (signalTypeFilter !== 'all') {
      filtered = filtered.filter(s => s.signalType === signalTypeFilter);
    }

    // Risk filter
    if (riskFilter !== 'all') {
      filtered = filtered.filter(s => s.riskLevel.toLowerCase() === riskFilter);
    }

    // Sector filter
    if (sectorFilter !== 'all') {
      filtered = filtered.filter(s => s.sector === sectorFilter);
    }

    // Date range filter
    if (dateRange !== 'all') {
      const now = new Date();
      filtered = filtered.filter(s => {
        const created = new Date(s.createdAt);
        if (dateRange === 'today') {
          return created.toDateString() === now.toDateString();
        } else if (dateRange === 'week') {
          const weekAgo = new Date(now.getTime() - 7 * 24 * 60 * 60 * 1000);
          return created >= weekAgo;
        } else if (dateRange === 'month') {
          const monthAgo = new Date(now.getTime() - 30 * 24 * 60 * 60 * 1000);
          return created >= monthAgo;
        }
        return true;
      });
    }

    // Price range filter
    if (priceMin || priceMax) {
      const min = priceMin ? parseFloat(priceMin) : 0;
      const max = priceMax ? parseFloat(priceMax) : Infinity;
      filtered = filtered.filter(s => {
        const price = s.currentPrice || 0;
        return price >= min && price <= max;
      });
    }

    // Sort
    filtered.sort((a, b) => {
      switch (sortBy) {
        case 'strength-desc': return b.strength - a.strength;
        case 'strength-asc': return a.strength - b.strength;
        case 'confidence-desc': return b.confidence - a.confidence;
        case 'potential-desc': return b.potentialReturn - a.potentialReturn;
        case 'date-desc': return new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime();
        case 'date-asc': return new Date(a.createdAt).getTime() - new Date(b.createdAt).getTime();
        default: return 0;
      }
    });

    return filtered;
  }, [signalsData?.signals, searchQuery, signalTypeFilter, riskFilter, sectorFilter, dateRange, priceMin, priceMax, sortBy]);

  // Export to CSV
  const exportToCSV = useCallback(() => {
    if (!filteredSignals.length) {
      notificationService.error('No signals to export');
      return;
    }

    const headers = ['Symbol', 'Stock Name', 'Signal', 'Strength', 'Confidence', 'Risk Level', 'Potential Return', 'Sector', 'Industry', 'Price', 'Target', 'Time Horizon', 'Reasoning', 'Date'];
    const rows = filteredSignals.map(s => [
      s.symbol,
      `"${s.stockName}"`,
      s.signalType.toUpperCase(),
      s.strength,
      `${(s.confidence * 100).toFixed(1)}%`,
      s.riskLevel,
      `${s.potentialReturn.toFixed(2)}%`,
      s.sector || '',
      s.industry || '',
      s.currentPrice?.toFixed(2) || '',
      s.priceTarget?.toFixed(2) || '',
      s.timeHorizon,
      `"${s.reasoning.replace(/"/g, '""')}"`,
      new Date(s.createdAt).toLocaleDateString(),
    ]);

    const csv = [headers.join(','), ...rows.map(r => r.join(','))].join('\n');
    const blob = new Blob([csv], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `trading-signals-${new Date().toISOString().split('T')[0]}.csv`;
    a.click();
    URL.revokeObjectURL(url);

    notificationService.success(`Exported ${filteredSignals.length} signals`);
  }, [filteredSignals]);

  // Manual refresh
  const handleRefresh = () => {
    refetch();
    setLastRefresh(new Date());
    notificationService.success('Signals refreshed');
  };

  // Clear all filters
  const clearFilters = () => {
    setSignalTypeFilter('all');
    setRiskFilter('all');
    setSectorFilter('all');
    setDateRange('all');
    setPriceMin('');
    setPriceMax('');
    setSearchQuery('');
    setSortBy('strength-desc');
  };

  // Stats
  const stats = useMemo(() => {
    if (!signalsData?.signals) return { buy: 0, sell: 0, hold: 0, total: 0 };
    return {
      buy: signalsData.signals.filter(s => s.signalType.includes('buy')).length,
      sell: signalsData.signals.filter(s => s.signalType.includes('sell')).length,
      hold: signalsData.signals.filter(s => s.signalType === 'hold').length,
      total: signalsData.signals.length,
    };
  }, [signalsData?.signals]);

  // Signal type badge
  const getSignalBadge = (type: string) => {
    const config: Record<string, { bg: string; text: string; label: string }> = {
      strong_buy: { bg: 'bg-emerald-500', text: 'text-white', label: 'STRONG BUY' },
      buy: { bg: 'bg-green-500/80', text: 'text-white', label: 'BUY' },
      hold: { bg: 'bg-amber-500', text: 'text-white', label: 'HOLD' },
      sell: { bg: 'bg-orange-500', text: 'text-white', label: 'SELL' },
      strong_sell: { bg: 'bg-red-600', text: 'text-white', label: 'STRONG SELL' },
    };
    const c = config[type] || config.hold;
    return <span className={`px-3 py-1 rounded-full text-xs font-bold ${c.bg} ${c.text}`}>{c.label}</span>;
  };

  const getSignalIcon = (type: string) => {
    const icons: Record<string, string> = {
      strong_buy: '🚀',
      buy: '📈',
      hold: '⏸️',
      sell: '📉',
      strong_sell: '🔻',
    };
    return icons[type] || '📊';
  };

  const formatCurrency = (value: number) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD',
    }).format(value);
  };

  const hasActiveFilters = signalTypeFilter !== 'all' || riskFilter !== 'all' || sectorFilter !== 'all' ||
    dateRange !== 'all' || priceMin || priceMax || searchQuery;

  return (
    <MainLayout>
      <div className="min-h-screen bg-gradient-to-b from-slate-900 via-slate-900 to-slate-800 py-8">
        <div className="max-w-7xl mx-auto px-4">
          {/* Header */}
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-8">
            <div>
              <h1 className="text-3xl font-bold text-white flex items-center gap-3">
                📡 Trading Signals
              </h1>
              <p className="text-slate-400 mt-1">
                AI-powered trading signals • {filteredSignals.length} of {stats.total} signals
                {hasActiveFilters && ' (filtered)'}
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-3">
              <label className="flex items-center gap-2 text-slate-400 text-sm cursor-pointer">
                <input
                  type="checkbox"
                  checked={autoRefresh}
                  onChange={(e) => setAutoRefresh(e.target.checked)}
                  className="rounded bg-slate-700 border-slate-600 text-indigo-500"
                />
                Auto-refresh
              </label>
              <Button onClick={handleRefresh} variant="secondary" size="sm">
                ↻ Refresh
              </Button>
              <Button onClick={exportToCSV} variant="secondary" size="sm">
                📥 Export CSV
              </Button>
            </div>
          </div>

          {/* Urgent Signals Banner */}
          {urgentSignals && urgentSignals.length > 0 && (
            <div className="bg-gradient-to-r from-amber-500/20 to-orange-500/20 border border-amber-500/50 rounded-xl p-6 mb-6">
              <div className="flex items-center gap-3 mb-4">
                <span className="text-2xl animate-pulse">🔔</span>
                <h2 className="text-xl font-bold text-white">Urgent Signals</h2>
                <span className="px-2 py-0.5 bg-amber-500 text-white text-xs rounded-full animate-pulse">
                  {urgentSignals.length} new
                </span>
              </div>
              <div className="flex flex-wrap gap-3">
                {urgentSignals.slice(0, 5).map((signal: Signal) => (
                  <button
                    key={`urgent-${signal.symbol}`}
                    onClick={() => router.push(`/stocks/${signal.symbol}`)}
                    className="flex items-center gap-2 bg-slate-800/50 hover:bg-slate-700/50 rounded-lg px-4 py-2 transition-colors"
                  >
                    <span>{getSignalIcon(signal.signalType)}</span>
                    <span className="text-white font-semibold">{signal.symbol}</span>
                    {getSignalBadge(signal.signalType)}
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Stats Cards */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
            <div className="bg-slate-800/50 rounded-xl p-4 border border-slate-700/50">
              <p className="text-slate-400 text-sm">Total Signals</p>
              <p className="text-2xl font-bold text-white">{stats.total}</p>
            </div>
            <div className="bg-emerald-500/10 rounded-xl p-4 border border-emerald-500/30">
              <p className="text-emerald-400 text-sm">Buy Signals</p>
              <p className="text-2xl font-bold text-emerald-400">{stats.buy}</p>
            </div>
            <div className="bg-amber-500/10 rounded-xl p-4 border border-amber-500/30">
              <p className="text-amber-400 text-sm">Hold Signals</p>
              <p className="text-2xl font-bold text-amber-400">{stats.hold}</p>
            </div>
            <div className="bg-red-500/10 rounded-xl p-4 border border-red-500/30">
              <p className="text-red-400 text-sm">Sell Signals</p>
              <p className="text-2xl font-bold text-red-400">{stats.sell}</p>
            </div>
          </div>

          {/* Search and Filters */}
          <div className="bg-slate-800/50 rounded-xl p-4 border border-slate-700/50 mb-6">
            <div className="flex flex-wrap gap-4 items-center">
              {/* Search */}
              <div className="flex-1 min-w-[200px]">
                <input
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Search by symbol, name, sector..."
                  className="w-full bg-slate-900 border border-slate-700 rounded-lg px-4 py-2 text-white focus:outline-none focus:border-indigo-500"
                />
              </div>

              {/* Signal Type Quick Filters */}
              <div className="flex flex-wrap gap-2">
                {SIGNAL_TYPES.map((type) => (
                  <button
                    key={type}
                    onClick={() => setSignalTypeFilter(type)}
                    className={`px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
                      signalTypeFilter === type
                        ? type === 'all' ? 'bg-indigo-500 text-white'
                          : type.includes('buy') ? 'bg-emerald-500 text-white'
                          : type.includes('sell') ? 'bg-red-500 text-white'
                          : 'bg-amber-500 text-white'
                        : 'bg-slate-700 text-slate-300 hover:bg-slate-600'
                    }`}
                  >
                    {type === 'all' ? 'All' : type.replace('_', ' ').toUpperCase()}
                  </button>
                ))}
              </div>

              {/* Toggle Advanced Filters */}
              <Button
                onClick={() => setShowFilters(!showFilters)}
                variant="secondary"
                size="sm"
              >
                {showFilters ? '▲ Less' : '▼ More'}
              </Button>

              {/* Clear Filters */}
              {hasActiveFilters && (
                <Button onClick={clearFilters} variant="secondary" size="sm">
                  ✕ Clear
                </Button>
              )}
            </div>

            {/* Advanced Filters */}
            {showFilters && (
              <div className="grid grid-cols-2 md:grid-cols-5 gap-4 mt-4 pt-4 border-t border-slate-700">
                {/* Sort */}
                <div>
                  <label className="block text-xs text-slate-400 mb-1">Sort By</label>
                  <select
                    value={sortBy}
                    onChange={(e) => setSortBy(e.target.value)}
                    className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-white text-sm"
                  >
                    {SORT_OPTIONS.map((opt) => (
                      <option key={opt.value} value={opt.value}>{opt.label}</option>
                    ))}
                  </select>
                </div>

                {/* Risk Level */}
                <div>
                  <label className="block text-xs text-slate-400 mb-1">Risk Level</label>
                  <select
                    value={riskFilter}
                    onChange={(e) => setRiskFilter(e.target.value)}
                    className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-white text-sm"
                  >
                    {RISK_LEVELS.map((r) => (
                      <option key={r} value={r}>{r === 'all' ? 'All Risks' : r.charAt(0).toUpperCase() + r.slice(1)}</option>
                    ))}
                  </select>
                </div>

                {/* Sector */}
                <div>
                  <label className="block text-xs text-slate-400 mb-1">Sector</label>
                  <select
                    value={sectorFilter}
                    onChange={(e) => setSectorFilter(e.target.value)}
                    className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-white text-sm"
                  >
                    {sectors.map((s) => (
                      <option key={s} value={s}>{s === 'all' ? 'All Sectors' : s}</option>
                    ))}
                  </select>
                </div>

                {/* Date Range */}
                <div>
                  <label className="block text-xs text-slate-400 mb-1">Date Range</label>
                  <select
                    value={dateRange}
                    onChange={(e) => setDateRange(e.target.value)}
                    className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-white text-sm"
                  >
                    {DATE_RANGES.map((d) => (
                      <option key={d.value} value={d.value}>{d.label}</option>
                    ))}
                  </select>
                </div>

                {/* Price Range */}
                <div>
                  <label className="block text-xs text-slate-400 mb-1">Price Range</label>
                  <div className="flex gap-2">
                    <input
                      type="number"
                      value={priceMin}
                      onChange={(e) => setPriceMin(e.target.value)}
                      placeholder="Min"
                      className="w-1/2 bg-slate-900 border border-slate-700 rounded-lg px-2 py-2 text-white text-sm"
                    />
                    <input
                      type="number"
                      value={priceMax}
                      onChange={(e) => setPriceMax(e.target.value)}
                      placeholder="Max"
                      className="w-1/2 bg-slate-900 border border-slate-700 rounded-lg px-2 py-2 text-white text-sm"
                    />
                  </div>
                </div>
              </div>
            )}
          </div>

          {/* Signals List */}
          {isLoading ? (
            <div className="space-y-4">
              {[1, 2, 3, 4, 5].map((i) => (
                <Skeleton key={i} className="h-40 w-full bg-slate-800 rounded-xl" />
              ))}
            </div>
          ) : filteredSignals.length > 0 ? (
            <div className="space-y-4">
              {filteredSignals.map((signal, index) => (
                <div
                  key={`${signal.symbol}-${signal.id}-${index}`}
                  className="bg-slate-800/50 rounded-xl border border-slate-700/50 overflow-hidden hover:border-slate-600 transition-all cursor-pointer group"
                  onClick={() => router.push(`/stocks/${signal.symbol}`)}
                >
                  <div className="p-6">
                    <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
                      {/* Left: Stock Info */}
                      <div className="flex items-center gap-4">
                        <span className="text-3xl">{getSignalIcon(signal.signalType)}</span>
                        <div>
                          <div className="flex items-center gap-3 mb-1">
                            <h3 className="text-xl font-bold text-white">{signal.symbol}</h3>
                            {getSignalBadge(signal.signalType)}
                            <span className={`px-2 py-0.5 rounded text-xs ${
                              signal.riskLevel === 'low' ? 'bg-green-500/20 text-green-400' :
                              signal.riskLevel === 'high' ? 'bg-red-500/20 text-red-400' :
                              'bg-amber-500/20 text-amber-400'
                            }`}>
                              {signal.riskLevel.toUpperCase()}
                            </span>
                          </div>
                          <p className="text-slate-400 text-sm">{signal.stockName}</p>
                          {signal.sector && (
                            <p className="text-slate-500 text-xs mt-1">
                              {signal.sector} {signal.industry && `• ${signal.industry}`}
                            </p>
                          )}
                        </div>
                      </div>

                      {/* Right: Metrics */}
                      <div className="flex items-center gap-6 md:gap-8">
                        {/* Strength */}
                        <div className="text-center">
                          <p className="text-xs text-slate-400 mb-1">Strength</p>
                          <div className="flex items-center gap-2">
                            <div className="w-16 h-2 bg-slate-700 rounded-full overflow-hidden">
                              <div
                                className={`h-full rounded-full ${
                                  signal.strength >= 7 ? 'bg-emerald-500' :
                                  signal.strength >= 4 ? 'bg-amber-500' : 'bg-red-500'
                                }`}
                                style={{ width: `${signal.strength * 10}%` }}
                              />
                            </div>
                            <span className="text-white font-mono text-sm font-semibold">{signal.strength}/10</span>
                          </div>
                        </div>

                        {/* Confidence */}
                        <div className="text-center">
                          <p className="text-xs text-slate-400 mb-1">Confidence</p>
                          <p className="text-white font-mono font-semibold">{(signal.confidence * 100).toFixed(0)}%</p>
                        </div>

                        {/* Potential Return */}
                        <div className="text-center">
                          <p className="text-xs text-slate-400 mb-1">Potential</p>
                          <p className={`font-mono font-semibold ${signal.potentialReturn >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
                            {signal.potentialReturn >= 0 ? '+' : ''}{signal.potentialReturn.toFixed(1)}%
                          </p>
                        </div>

                        {/* Price */}
                        {signal.currentPrice && (
                          <div className="text-center">
                            <p className="text-xs text-slate-400 mb-1">Price</p>
                            <p className="text-white font-mono">{formatCurrency(signal.currentPrice)}</p>
                          </div>
                        )}
                      </div>
                    </div>

                    {/* Reasoning */}
                    {signal.reasoning && (
                      <div className="mt-4 pt-4 border-t border-slate-700/50">
                        <p className="text-slate-300 text-sm line-clamp-2">{signal.reasoning}</p>
                      </div>
                    )}

                    {/* Footer */}
                    <div className="flex items-center justify-between mt-4 text-xs text-slate-500">
                      <div className="flex items-center gap-4">
                        <span>{signal.timeHorizon} term</span>
                        <span>•</span>
                        <span>{new Date(signal.createdAt).toLocaleString()}</span>
                      </div>
                      <span className="text-indigo-400 opacity-0 group-hover:opacity-100 transition-opacity">
                        View stock →
                      </span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="bg-slate-800/50 rounded-xl p-12 border border-slate-700/50 text-center">
              <div className="text-6xl mb-4">📭</div>
              <h2 className="text-xl font-bold text-white mb-2">No signals found</h2>
              <p className="text-slate-400 mb-4">
                {hasActiveFilters
                  ? 'Try adjusting your filters or clearing them'
                  : 'Run some stock analyses to generate trading signals'}
              </p>
              <div className="flex justify-center gap-3">
                {hasActiveFilters && (
                  <Button onClick={clearFilters} variant="secondary">
                    Clear Filters
                  </Button>
                )}
                <Button onClick={() => router.push('/stocks')} variant="primary">
                  Discover Stocks
                </Button>
              </div>
            </div>
          )}

          {/* Last Updated Footer */}
          <div className="mt-6 text-center text-xs text-slate-500">
            Last updated: {lastRefresh.toLocaleTimeString()} {autoRefresh && '• Auto-refreshing every 60s'}
          </div>
        </div>
      </div>
    </MainLayout>
  );
}
