import type { HTMLAttributes, ReactNode } from 'react';
import { cn } from '../utils/cn';

interface StatGridProps extends HTMLAttributes<HTMLDivElement> {
  columns?: 2 | 3 | 4 | 6;
  children?: ReactNode;
}

const COLS: Record<NonNullable<StatGridProps['columns']>, string> = {
  2: 'sm:grid-cols-2',
  3: 'sm:grid-cols-2 lg:grid-cols-3',
  4: 'sm:grid-cols-2 lg:grid-cols-4',
  6: 'sm:grid-cols-3 lg:grid-cols-6',
};

export function StatGrid({ columns = 3, className, children, ...rest }: StatGridProps) {
  return (
    <div className={cn('grid gap-gutter grid-cols-1', COLS[columns], className)} {...rest}>
      {children}
    </div>
  );
}
