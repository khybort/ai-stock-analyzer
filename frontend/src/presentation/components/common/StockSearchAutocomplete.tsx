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

const MIN_QUERY_LENGTH = 2;
const DEBOUNCE_MS = 250;

interface StockSearchAutocompleteProps {
  onSelect?: (stock: Stock) => void;
  placeholder?: string;
  className?: string;
}

export default function StockSearchAutocomplete({
  onSelect,
  placeholder = 'Search by symbol or company (min 2 chars)…',
  className = '',
}: StockSearchAutocompleteProps) {
  const router = useRouter();
  const [query, setQuery] = useState('');
  const [isOpen, setIsOpen] = useState(false);
  const [selectedIndex, setSelectedIndex] = useState(-1);
  const inputRef = useRef<HTMLInputElement>(null);
  const dropdownRef = useRef<HTMLDivElement>(null);
  const debouncedQuery = useDebounce(query, DEBOUNCE_MS);

  const { data: stocks, isFetching, isError, error } = useQuery<Stock[]>({
    queryKey: ['stocks', 'search', debouncedQuery],
    queryFn: async () => {
      if (debouncedQuery.length < MIN_QUERY_LENGTH) return [];
      return stockRepository.search(debouncedQuery, 10);
    },
    enabled: debouncedQuery.length >= MIN_QUERY_LENGTH,
    retry: 1,
    staleTime: 30_000,
  });

  // Keep dropdown open whenever the user is typing a meaningful query.
  // We let the dropdown itself decide whether to show results, a spinner,
  // an empty state, or an error — instead of conditionally rendering nothing.
  useEffect(() => {
    setIsOpen(query.length >= MIN_QUERY_LENGTH);
    setSelectedIndex(-1);
  }, [query]);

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
    if (!isOpen) return;
    const count = stocks?.length ?? 0;

    switch (e.key) {
      case 'ArrowDown':
        e.preventDefault();
        if (count > 0) setSelectedIndex((p) => (p < count - 1 ? p + 1 : p));
        break;
      case 'ArrowUp':
        e.preventDefault();
        if (count > 0) setSelectedIndex((p) => (p > 0 ? p - 1 : -1));
        break;
      case 'Enter':
        e.preventDefault();
        if (selectedIndex >= 0 && stocks && stocks[selectedIndex]) {
          handleSelect(stocks[selectedIndex]);
        } else if (count === 1 && stocks) {
          // Single suggestion → enter selects it
          handleSelect(stocks[0]);
        }
        break;
      case 'Escape':
        setIsOpen(false);
        setSelectedIndex(-1);
        break;
    }
  };

  // The query the user has typed is at least MIN_QUERY_LENGTH chars but the
  // debounced query hasn't caught up yet — show "Searching…" preemptively.
  const debounceLag = query.length >= MIN_QUERY_LENGTH && query !== debouncedQuery;
  const showSpinner = isFetching || debounceLag;
  const showEmpty = !showSpinner && !isError && (stocks?.length ?? 0) === 0;
  const showResults = !isError && (stocks?.length ?? 0) > 0;

  return (
    <div className={`relative ${className}`} style={{ zIndex: 1 }}>
      <div className="relative">
        <input
          ref={inputRef}
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyDown={handleKeyDown}
          onFocus={() => {
            if (query.length >= MIN_QUERY_LENGTH) setIsOpen(true);
          }}
          placeholder={placeholder}
          autoComplete="off"
          spellCheck={false}
          aria-label="Search stocks"
          aria-autocomplete="list"
          aria-expanded={isOpen}
          aria-controls="stock-search-listbox"
          className="w-full pl-10 pr-10 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent"
        />
        {/* Search icon */}
        <svg
          className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400 pointer-events-none"
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
        >
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-4.35-4.35M11 19a8 8 0 1 1 0-16 8 8 0 0 1 0 16z" />
        </svg>
        {/* Spinner */}
        {showSpinner && (
          <div className="absolute right-3 top-1/2 -translate-y-1/2">
            <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-primary-500" />
          </div>
        )}
        {/* Clear button */}
        {!showSpinner && query.length > 0 && (
          <button
            type="button"
            onClick={() => {
              setQuery('');
              setIsOpen(false);
              inputRef.current?.focus();
            }}
            className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
            aria-label="Clear search"
          >
            ×
          </button>
        )}
      </div>

      {isOpen && (
        <div
          ref={dropdownRef}
          id="stock-search-listbox"
          role="listbox"
          className="absolute z-[9999] w-full mt-1 bg-white border border-gray-200 rounded-lg shadow-2xl overflow-hidden"
          style={{ top: '100%', left: 0, right: 0, maxHeight: '360px', overflowY: 'auto' }}
        >
          {showSpinner && (
            <div className="px-4 py-3 text-sm text-gray-500 flex items-center gap-2">
              <div className="animate-spin rounded-full h-3.5 w-3.5 border-b-2 border-primary-500" />
              Searching for &ldquo;{query}&rdquo;…
            </div>
          )}

          {isError && (
            <div className="px-4 py-3 text-sm text-red-600">
              {(error as Error)?.message || 'Search failed. Please try again.'}
            </div>
          )}

          {showResults && (
            <ul className="py-1">
              {stocks!.map((stock, index) => (
                <li
                  key={`${stock.symbol}-${index}`}
                  role="option"
                  aria-selected={index === selectedIndex}
                  onMouseEnter={() => setSelectedIndex(index)}
                  onClick={() => handleSelect(stock)}
                  className={`px-4 py-3 cursor-pointer ${
                    index === selectedIndex ? 'bg-primary-50' : 'hover:bg-gray-50'
                  }`}
                >
                  <div className="flex items-center justify-between gap-3">
                    <div className="flex-1 min-w-0">
                      <div className="flex items-baseline gap-2">
                        <span className="font-semibold text-gray-900">{stock.symbol}</span>
                        {stock.exchange && (
                          <span className="text-xs text-gray-400">{stock.exchange}</span>
                        )}
                      </div>
                      <div className="text-sm text-gray-600 truncate">{stock.name}</div>
                    </div>
                    {stock.sector && (
                      <div className="text-xs text-gray-500 flex-shrink-0">{stock.sector}</div>
                    )}
                  </div>
                </li>
              ))}
            </ul>
          )}

          {showEmpty && (
            <div className="px-4 py-3 text-sm text-gray-500">
              No matches for &ldquo;{query}&rdquo;.
            </div>
          )}
        </div>
      )}
    </div>
  );
}
