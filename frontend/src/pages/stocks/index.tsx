/**
 * Stock Search Page
 * Clean Architecture - Presentation Layer
 */
import { useState } from 'react';
import { useRouter } from 'next/router';
import MainLayout from '@/presentation/layouts/MainLayout';
import { useAuth } from '@/presentation/hooks/useAuth';
import { Stock } from '@/domain/entities/Stock';
import StockSearchAutocomplete from '@/presentation/components/common/StockSearchAutocomplete';

export default function StocksPage() {
  useAuth('/login');
  const router = useRouter();
  const [selectedStock, setSelectedStock] = useState<Stock | null>(null);

  const handleStockSelect = (stock: Stock) => {
    setSelectedStock(stock);
    // Navigate to stock detail page
    router.push(`/stocks/${stock.symbol}`);
  };

  return (
    <MainLayout>
      <div className="px-4 py-6 sm:px-0">
        <div className="mb-6">
          <h1 className="text-3xl font-bold text-gray-900">Stock Search</h1>
          <p className="mt-1 text-sm text-gray-500">Search for stocks to analyze</p>
        </div>

        {/* Search Autocomplete */}
        <div className="mb-6">
          <StockSearchAutocomplete
            onSelect={handleStockSelect}
            placeholder="Search for any stock by symbol or company name..."
            className="max-w-2xl"
          />
        </div>

        {/* Selected Stock Info */}
        {selectedStock && (
          <div className="mt-6 bg-white shadow rounded-lg p-6">
            <h2 className="text-xl font-semibold text-gray-900 mb-4">Selected Stock</h2>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <div className="text-sm text-gray-500">Symbol</div>
                <div className="text-lg font-semibold text-gray-900">{selectedStock.symbol}</div>
              </div>
              <div>
                <div className="text-sm text-gray-500">Name</div>
                <div className="text-lg font-semibold text-gray-900">{selectedStock.name}</div>
              </div>
              {selectedStock.exchange && (
                <div>
                  <div className="text-sm text-gray-500">Exchange</div>
                  <div className="text-lg font-semibold text-gray-900">{selectedStock.exchange}</div>
                </div>
              )}
              {selectedStock.sector && (
                <div>
                  <div className="text-sm text-gray-500">Sector</div>
                  <div className="text-lg font-semibold text-gray-900">{selectedStock.sector}</div>
                </div>
              )}
            </div>
            <div className="mt-4">
              <a
                href={`/stocks/${selectedStock.symbol}`}
                className="inline-block px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition-colors"
              >
                View Details & Analysis
              </a>
            </div>
          </div>
        )}

        {!selectedStock && (
          <div className="text-center py-12 bg-gray-50 rounded-lg">
            <div className="text-center">
              <svg
                className="mx-auto h-12 w-12 text-gray-400"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"
                />
              </svg>
              <h3 className="mt-2 text-sm font-medium text-gray-900">Search for stocks</h3>
              <p className="mt-1 text-sm text-gray-500">
                Start typing to search for any stock by symbol or company name
              </p>
              <p className="mt-2 text-xs text-gray-400">
                Examples: AAPL, Microsoft, TSLA, Apple Inc., etc.
              </p>
            </div>
          </div>
        )}
      </div>
    </MainLayout>
  );
}

