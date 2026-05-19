/**
 * News Pulse Widget — aggregate sentiment signal across the user's watchlist.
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

const SENTIMENT_THEME = {
  bullish: { badge: 'bg-success-100 text-success-700', label: 'Bullish' },
  bearish: { badge: 'bg-error/10 text-error', label: 'Bearish' },
  neutral: { badge: 'bg-gray-100 text-gray-700', label: 'Neutral' },
} as const;

interface NewsPulseWidgetProps {
  widget: Widget;
}

export default function NewsPulseWidget({ widget }: NewsPulseWidgetProps) {
  const previewLimit = (widget.config as any).preview_limit ?? 5;
  const hours = (widget.config as any).hours ?? 24;

  const { data, isLoading } = useQuery({
    queryKey: ['news', 'pulse', hours, previewLimit],
    queryFn: () => newsRepository.getPulse(hours, previewLimit),
    staleTime: 5 * 60_000,
  });

  return (
    <div className="bg-white shadow rounded-lg p-4">
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-lg font-semibold text-gray-900">News Pulse</h3>
        {data && (
          <span
            className={`text-xs font-bold px-2 py-1 rounded-full ${SENTIMENT_THEME[data.sentiment].badge}`}
          >
            {SENTIMENT_THEME[data.sentiment].label}
          </span>
        )}
      </div>
      {isLoading ? (
        <p className="text-sm text-gray-500">Loading…</p>
      ) : !data || data.total === 0 ? (
        <p className="text-sm text-gray-500">
          No news yet in the last {hours}h. News for watchlist symbols will appear here.
        </p>
      ) : (
        <>
          <div className="grid grid-cols-3 gap-2 mb-3 text-center text-xs">
            <div className="bg-success-50 rounded p-2">
              <p className="text-success-700 font-bold text-lg">{data.counts.positive}</p>
              <p className="text-success-700/80">Positive</p>
            </div>
            <div className="bg-gray-50 rounded p-2">
              <p className="text-gray-700 font-bold text-lg">{data.counts.neutral}</p>
              <p className="text-gray-700/80">Neutral</p>
            </div>
            <div className="bg-red-50 rounded p-2">
              <p className="text-error font-bold text-lg">{data.counts.negative}</p>
              <p className="text-error/80">Negative</p>
            </div>
          </div>
          {data.recentArticles.length > 0 && (
            <div className="flex flex-col">
              {data.recentArticles.map((article) => (
                <NewsListItem key={article.id} article={article} />
              ))}
            </div>
          )}
        </>
      )}
    </div>
  );
}
