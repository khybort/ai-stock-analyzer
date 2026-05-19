import { cn } from '../utils/cn';
import { MaterialIcon } from './MaterialIcon';

interface PaginationProps {
  page: number;
  totalPages: number;
  onPageChange: (page: number) => void;
  className?: string;
}

function pageList(current: number, total: number): (number | 'gap')[] {
  if (total <= 7) return Array.from({ length: total }, (_, i) => i + 1);
  if (current <= 4) return [1, 2, 3, 4, 5, 'gap', total];
  if (current >= total - 3) return [1, 'gap', total - 4, total - 3, total - 2, total - 1, total];
  return [1, 'gap', current - 1, current, current + 1, 'gap', total];
}

export function Pagination({ page, totalPages, onPageChange, className }: PaginationProps) {
  if (totalPages <= 1) return null;
  const items = pageList(page, totalPages);
  return (
    <nav className={cn('flex items-center gap-1', className)} aria-label="Pagination">
      <button
        type="button"
        aria-label="Previous page"
        disabled={page <= 1}
        onClick={() => onPageChange(page - 1)}
        className={cn(
          'p-1.5 rounded-lg text-on-surface-variant hover:bg-surface-container-high',
          'disabled:opacity-30 disabled:hover:bg-transparent',
        )}
      >
        <MaterialIcon name="chevron_left" size={20} />
      </button>
      {items.map((item, idx) =>
        item === 'gap' ? (
          <span key={`gap-${idx}`} className="px-2 text-on-surface-variant">
            …
          </span>
        ) : (
          <button
            key={item}
            type="button"
            onClick={() => onPageChange(item)}
            aria-current={item === page ? 'page' : undefined}
            className={cn(
              'w-8 h-8 rounded-lg text-body-sm font-bold',
              item === page
                ? 'bg-primary text-on-primary'
                : 'hover:bg-surface-container-high text-on-surface-variant',
            )}
          >
            {item}
          </button>
        ),
      )}
      <button
        type="button"
        aria-label="Next page"
        disabled={page >= totalPages}
        onClick={() => onPageChange(page + 1)}
        className={cn(
          'p-1.5 rounded-lg text-on-surface-variant hover:bg-surface-container-high',
          'disabled:opacity-30 disabled:hover:bg-transparent',
        )}
      >
        <MaterialIcon name="chevron_right" size={20} />
      </button>
    </nav>
  );
}
