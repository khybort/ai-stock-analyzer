/**
 * Stock Search Page
 * Clean Architecture - Presentation Layer
 */
import { useState, FormEvent } from 'react';
import { useRouter } from 'next/router';
import MainLayout from '@/presentation/layouts/MainLayout';
import { useAuth } from '@/presentation/hooks/useAuth';
import { StockRepository } from '@/infrastructure/repositories/StockRepository';
import { ApiClient } from '@/infrastructure/clients/ApiClient';
import { AuthService } from '@/infrastructure/services/AuthService';
import { Stock } from '@/domain/entities/Stock';
import { useQuery } from '@tanstack/react-query';
import Button from '@/presentation/components/common/Button';
import Input from '@/presentation/components/common/Input';

const authService = new AuthService();
const apiClient = new ApiClient(process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000', authService);
const stockRepository = new StockRepository(apiClient);

export default function StocksPage() {
  useAuth('/login');
  const router = useRouter();
  const [searchQuery, setSearchQuery] = useState('');
  const [searchTerm, setSearchTerm] = useState('');

  const { data: stocks, isLoading, refetch } = useQuery<Stock[]>({
    queryKey: ['stocks', 'search', searchTerm],
    queryFn: () => stockRepository.search(searchTerm, 20),
    enabled: searchTerm.length > 0,
  });

  const handleSearch = (e: FormEvent) => {
    e.preventDefault();
    if (searchQuery.trim().length > 0) {
      setSearchTerm(searchQuery.trim().toUpperCase());
      refetch();
    }
  };

  const handleStockClick = (symbol: string) => {
    router.push(`/stocks/${symbol}`);
  };

  return (
    <MainLayout>
      <div className="px-4 py-6 sm:px-0">
        <div className="mb-6">
          <h1 className="text-3xl font-bold text-gray-900">Stock Search</h1>
          <p className="mt-1 text-sm text-gray-500">Search for stocks to analyze</p>
        </div>

        {/* Search Form */}
        <form onSubmit={handleSearch} className="mb-6">
          <div className="flex gap-4">
            <div className="flex-1">
              <Input
                type="text"
                placeholder="Enter stock symbol (e.g., AAPL, MSFT, GOOGL)"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value.toUpperCase())}
                className="w-full"
              />
            </div>
            <Button type="submit" isLoading={isLoading}>
              Search
            </Button>
          </div>
        </form>

        {/* Search Results */}
        {searchTerm && (
          <div>
            <h2 className="text-xl font-semibold text-gray-900 mb-4">
              Search Results for &quot;{searchTerm}&quot;
            </h2>
            {isLoading ? (
              <div className="text-center py-8">
                <div className="inline-block animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600"></div>
                <p className="mt-2 text-gray-500">Searching...</p>
              </div>
            ) : stocks && stocks.length > 0 ? (
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
                {stocks.map((stock) => (
                  <div
                    key={stock.id}
                    onClick={() => handleStockClick(stock.symbol)}
                    className="bg-white overflow-hidden shadow rounded-lg cursor-pointer hover:shadow-lg transition-shadow"
                  >
                    <div className="p-5">
                      <div className="flex items-center justify-between">
                        <div>
                          <h3 className="text-lg font-semibold text-gray-900">{stock.symbol}</h3>
                          <p className="text-sm text-gray-500">{stock.name}</p>
                        </div>
                        <div className="text-right">
                          <span className="text-xs text-gray-500">{stock.exchange}</span>
                        </div>
                      </div>
                      {stock.sector && (
                        <div className="mt-3">
                          <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-primary-100 text-primary-800">
                            {stock.sector}
                          </span>
                        </div>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="bg-white shadow rounded-lg p-8 text-center">
                <p className="text-gray-500">No stocks found for &quot;{searchTerm}&quot;</p>
              </div>
            )}
          </div>
        )}

        {/* Popular Stocks */}
        {!searchTerm && (
          <div>
            <h2 className="text-xl font-semibold text-gray-900 mb-4">Popular Stocks</h2>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA', 'NVDA'].map((symbol) => (
                <div
                  key={symbol}
                  onClick={() => handleStockClick(symbol)}
                  className="bg-white overflow-hidden shadow rounded-lg cursor-pointer hover:shadow-lg transition-shadow"
                >
                  <div className="p-5">
                    <h3 className="text-lg font-semibold text-gray-900">{symbol}</h3>
                    <p className="text-sm text-gray-500 mt-1">Click to view details</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </MainLayout>
  );
}

