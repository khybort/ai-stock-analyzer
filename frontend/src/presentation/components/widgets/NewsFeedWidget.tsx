/**
 * News Feed Widget — latest articles for a single configured stock symbol.
 */
import { useQuery } from '@tanstack/react-query';
import { Widget } from '@/domain/entities/Widget';
import { NewsRepository } from '@/infrastructure/repositories/NewsRepository';
import { ApiClient } from '@/infrastructure/clients/ApiClient';
import { AuthService } from '@/infrastructure/services/AuthService';
import NewsListItem from '../news/NewsListItem';

const authService = new AuthService();
const apiClient = new ApiClient(
  process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000',
  authService,
);
const newsRepository = new NewsRepository(apiClient);

interface NewsFeedWidgetProps {
  widget: Widget;
}

export default function NewsFeedWidget({ widget }: NewsFeedWidgetProps) {
  const symbol = widget.config.stockSymbol || (widget.config as any).stock_symbol;
  const limit = (widget.config as any).limit ?? 5;

  const { data, isLoading } = useQuery({
    queryKey: ['news', 'symbol', symbol, limit],
    queryFn: () => newsRepository.getForSymbol(String(symbol), limit),
    enabled: Boolean(symbol),
    staleTime: 5 * 60_000,
  });

  if (!symbol) {
    return (
      <div className="bg-white shadow rounded-lg p-4">
        <p className="text-sm text-gray-500">News widget: configure a stockSymbol</p>
      </div>
    );
  }

  return (
    <div className="bg-white shadow rounded-lg p-4">
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-lg font-semibold text-gray-900">News · {symbol}</h3>
      </div>
      {isLoading ? (
        <p className="text-sm text-gray-500">Loading news…</p>
      ) : data && data.length > 0 ? (
        <div className="flex flex-col">
          {data.map((article) => (
            <NewsListItem key={article.id} article={article} />
          ))}
        </div>
      ) : (
        <p className="text-sm text-gray-500">No recent news.</p>
      )}
    </div>
  );
}
