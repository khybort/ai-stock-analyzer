/**
 * Compact news article row — title (external link), source · relative time,
 * sentiment dot. Used inside Stock Detail "Latest News" card and widgets.
 */
import type { NewsArticle, NewsSentiment } from '@/domain/entities/News';

const SENTIMENT_STYLES: Record<NewsSentiment, { dot: string; label: string }> = {
  positive: { dot: 'bg-success-500', label: 'Bullish' },
  neutral: { dot: 'bg-gray-400', label: 'Neutral' },
  negative: { dot: 'bg-error', label: 'Bearish' },
};

function relativeTime(iso: string): string {
  const then = new Date(iso).getTime();
  if (Number.isNaN(then)) return '';
  const diff = (Date.now() - then) / 1000;
  if (diff < 60) return 'just now';
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
  return `${Math.floor(diff / 86400)}d ago`;
}

interface NewsListItemProps {
  article: NewsArticle;
}

export default function NewsListItem({ article }: NewsListItemProps) {
  const styles = SENTIMENT_STYLES[article.sentiment] || SENTIMENT_STYLES.neutral;
  return (
    <a
      href={article.url}
      target="_blank"
      rel="noopener noreferrer"
      className="block py-2 border-b last:border-b-0 border-outline-variant/40 hover:bg-surface-container-low transition-colors"
    >
      <div className="flex items-start gap-2">
        <span
          className={`mt-1.5 w-2 h-2 rounded-full flex-shrink-0 ${styles.dot}`}
          title={styles.label}
        />
        <div className="flex-1 min-w-0">
          <p className="text-body-sm text-on-surface font-medium line-clamp-2">
            {article.title}
          </p>
          <p className="text-label-md text-on-surface-variant mt-0.5">
            {article.source} · {relativeTime(article.publishedAt)}
          </p>
        </div>
      </div>
    </a>
  );
}
