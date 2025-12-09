/**
 * Stock Search Autocomplete Component
 * Clean Architecture - Presentation Layer
 */
import { useState, useEffect, useRef } from 'react';
import { useRouter } from 'next/router';
import { Stock } from '@/domain/entities/Stock';
import { StockRepository } from '@/infrastructure/repositories/StockRepository';
import { ApiClient } from '@/infrastructure/clients/ApiClient';
import { AuthService } from '@/infrastructure/services/AuthService';
import { useQuery } from '@tanstack/react-query';
import { useDebounce } from '@/presentation/hooks/useDebounce';

const authService = new AuthService();
const apiClient = new ApiClient(process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000', authService);
const stockRepository = new StockRepository(apiClient);

interface StockSearchAutocompleteProps {
  onSelect?: (stock: Stock) => void;
  placeholder?: string;
  className?: string;
}

export default function StockSearchAutocomplete({
  onSelect,
  placeholder = 'Search for any stock by symbol or company name...',
  className = '',
}: StockSearchAutocompleteProps) {
  const router = useRouter();
  const [query, setQuery] = useState('');
  const [isOpen, setIsOpen] = useState(false);
  const [selectedIndex, setSelectedIndex] = useState(-1);
  const inputRef = useRef<HTMLInputElement>(null);
  const dropdownRef = useRef<HTMLDivElement>(null);
  const debouncedQuery = useDebounce(query, 300);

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
    setIsOpen(query.length > 0 && (stocks?.length || 0) > 0);
  }, [query, stocks]);

  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (
        dropdownRef.current &&
        !dropdownRef.current.contains(event.target as Node) &&
        inputRef.current &&
        !inputRef.current.contains(event.target as Node)
      ) {
        setIsOpen(false);
      }
    };

    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const handleSelect = (stock: Stock) => {
    setQuery('');
    setIsOpen(false);
    if (onSelect) {
      onSelect(stock);
    } else {
      router.push(`/stocks/${stock.symbol}`);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (!isOpen || !stocks || stocks.length === 0) return;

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
          handleSelect(stocks[selectedIndex]);
        }
        break;
      case 'Escape':
        setIsOpen(false);
        setSelectedIndex(-1);
        break;
    }
  };

  return (
    <div className={`relative ${className}`} style={{ zIndex: 1 }}>
      <div className="relative">
        <input
          ref={inputRef}
          type="text"
          value={query}
          onChange={(e) => {
            setQuery(e.target.value);
            setSelectedIndex(-1);
          }}
          onKeyDown={handleKeyDown}
          onFocus={() => {
            if (query.length > 0 && stocks && stocks.length > 0) {
              setIsOpen(true);
            }
          }}
          placeholder={placeholder}
          className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent"
        />
        {isLoading && (
          <div className="absolute right-3 top-1/2 transform -translate-y-1/2">
            <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-primary-500"></div>
          </div>
        )}
      </div>

      {isOpen && stocks && stocks.length > 0 && (
        <div
          ref={dropdownRef}
          className="absolute z-[9999] w-full mt-1 bg-white border border-gray-300 rounded-lg shadow-2xl"
          style={{ 
            position: 'absolute',
            top: '100%',
            left: 0,
            right: 0,
            maxHeight: '320px',
            overflowY: 'auto',
            overflowX: 'hidden',
          }}
        >
          <div className="py-1">
            {stocks.map((stock, index) => (
              <div
                key={`${stock.symbol}-${index}`}
                onClick={() => handleSelect(stock)}
                className={`px-4 py-3 cursor-pointer hover:bg-gray-50 ${
                  index === selectedIndex ? 'bg-primary-50' : ''
                }`}
              >
                <div className="flex items-center justify-between">
                  <div className="flex-1 min-w-0">
                    <div className="font-semibold text-gray-900 truncate">{stock.symbol}</div>
                    <div className="text-sm text-gray-500 truncate">{stock.name}</div>
                    {stock.exchange && (
                      <div className="text-xs text-gray-400 mt-1">{stock.exchange}</div>
                    )}
                  </div>
                  {stock.sector && (
                    <div className="text-xs text-gray-400 ml-4 flex-shrink-0">{stock.sector}</div>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {isOpen && !isLoading && (!stocks || stocks.length === 0) && query.length > 0 && (
        <div 
          className="absolute z-[9999] w-full mt-1 bg-white border border-gray-300 rounded-lg shadow-2xl p-4 text-center text-gray-500"
          style={{
            position: 'absolute',
            top: '100%',
            left: 0,
            right: 0,
          }}
        >
          No stocks found
        </div>
      )}
    </div>
  );
}

