import type { ReactNode } from 'react';
import { cn } from '../utils/cn';
import { Card } from '../primitives/Card';
import { IconButton } from '../primitives/IconButton';
import { Tabs } from '../primitives/Tabs';
import { Spinner } from '../primitives/Spinner';
import { EmptyState } from '../primitives/EmptyState';

export interface ChartRange {
  id: string;
  label: string;
}

interface ChartFrameProps {
  title?: ReactNode;
  legend?: ReactNode;
  ranges?: ChartRange[];
  activeRange?: string;
  onRangeChange?: (id: string) => void;
  height?: number | string;
  loading?: boolean;
  empty?: boolean;
  emptyMessage?: string;
  onFullscreen?: () => void;
  children?: ReactNode;
  className?: string;
}

const DEFAULT_RANGES: ChartRange[] = [
  { id: '1d', label: '1D' },
  { id: '5d', label: '5D' },
  { id: '1m', label: '1M' },
  { id: '6m', label: '6M' },
  { id: 'ytd', label: 'YTD' },
  { id: 'max', label: 'MAX' },
];

export function ChartFrame({
  title,
  legend,
  ranges = DEFAULT_RANGES,
  activeRange,
  onRangeChange,
  height = 380,
  loading,
  empty,
  emptyMessage = 'No chart data available',
  onFullscreen,
  children,
  className,
}: ChartFrameProps) {
  return (
    <Card variant="glass" padded={false} className={cn('p-md flex flex-col', className)}>
      <div className="flex flex-wrap items-center justify-between gap-sm mb-md">
        <div className="flex items-center gap-md flex-1 min-w-0">
          {title ? <h3 className="text-headline-sm text-on-surface">{title}</h3> : null}
          {legend ? <div className="flex items-center gap-md">{legend}</div> : null}
        </div>
        <div className="flex items-center gap-sm">
          {ranges.length > 0 ? (
            <Tabs
              variant="segmented"
              tabs={ranges.map((r) => ({ id: r.id, label: r.label }))}
              active={activeRange}
              onChange={onRangeChange}
            />
          ) : null}
          {onFullscreen ? (
            <IconButton icon="fullscreen" label="Fullscreen" size="sm" onClick={onFullscreen} />
          ) : null}
        </div>
      </div>
      <div
        style={{ height }}
        className="relative w-full rounded-xl overflow-hidden bg-surface-container-low/40"
      >
        {loading ? (
          <div className="absolute inset-0 flex items-center justify-center">
            <Spinner size="lg" />
          </div>
        ) : empty ? (
          <div className="absolute inset-0 flex items-center justify-center">
            <EmptyState icon="show_chart" title="No data" description={emptyMessage} />
          </div>
        ) : (
          children
        )}
      </div>
    </Card>
  );
}

interface LegendItemProps {
  color: string;
  label: ReactNode;
  muted?: boolean;
}

export function ChartLegendItem({ color, label, muted }: LegendItemProps) {
  const resolved = color.startsWith('#') || color.startsWith('rgb') ? color : `var(--color-${color})`;
  return (
    <span className="inline-flex items-center gap-2 text-label-md">
      <span className="w-3 h-3 rounded-full" style={{ background: resolved }} />
      <span className={muted ? 'text-on-surface-variant' : 'text-on-surface'}>{label}</span>
    </span>
  );
}
