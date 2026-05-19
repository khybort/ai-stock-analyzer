import { cn } from '../utils/cn';

interface HeatmapCell {
  label: string;
  changePct: number;
  /** Optional explicit size hint: 1 = standard, 2 = double-cell. */
  span?: 1 | 2;
}

interface SectorHeatmapProps {
  cells: HeatmapCell[];
  className?: string;
}

function tone(pct: number): string {
  if (pct > 1.5) return 'bg-price-up/30 border-price-up/40 text-price-up';
  if (pct > 0) return 'bg-price-up/15 border-price-up/30 text-price-up';
  if (pct < -1.5) return 'bg-price-down/30 border-price-down/40 text-price-down';
  if (pct < 0) return 'bg-price-down/15 border-price-down/30 text-price-down';
  return 'bg-surface-container-high border-outline-variant text-on-surface';
}

export function SectorHeatmap({ cells, className }: SectorHeatmapProps) {
  return (
    <div className={cn('grid grid-cols-4 gap-sm', className)}>
      {cells.map((c) => (
        <div
          key={c.label}
          className={cn(
            'rounded-xl p-sm flex flex-col justify-between border',
            'hover:shadow-overlay transition-shadow duration-fast',
            tone(c.changePct),
            c.span === 2 && 'col-span-2 row-span-2',
          )}
        >
          <span className="text-label-caps uppercase">{c.label}</span>
          <span className="text-headline-sm font-bold num">
            {c.changePct > 0 ? '+' : ''}
            {c.changePct.toFixed(1)}%
          </span>
        </div>
      ))}
    </div>
  );
}
