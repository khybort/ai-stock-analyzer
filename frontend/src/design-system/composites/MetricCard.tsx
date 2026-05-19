import type { ReactNode } from 'react';
import { cn } from '../utils/cn';
import { Card } from '../primitives/Card';
import { DeltaBadge } from './DeltaBadge';
import { SparklineMini } from './SparklineMini';

interface MetricCardProps {
  label: ReactNode;
  value: ReactNode;
  deltaPct?: number;
  hint?: ReactNode;
  icon?: ReactNode;
  sparkline?: number[];
  variant?: 'solid' | 'glass' | 'soft';
  accent?: 'none' | 'primary' | 'success' | 'danger' | 'ai';
  className?: string;
}

const ACCENT: Record<NonNullable<MetricCardProps['accent']>, string> = {
  none: '',
  primary: 'border-t-2 border-primary',
  success: 'border-t-2 border-price-up',
  danger: 'border-t-2 border-price-down',
  ai: 'border-l-4 border-ai-accent shadow-ai-glow',
};

export function MetricCard({
  label,
  value,
  deltaPct,
  hint,
  icon,
  sparkline,
  variant = 'glass',
  accent = 'none',
  className,
}: MetricCardProps) {
  return (
    <Card
      variant={variant}
      padded={false}
      className={cn('p-[var(--metric-card-padding)] flex flex-col gap-sm', ACCENT[accent], className)}
    >
      <div className="flex items-start justify-between gap-sm">
        <span className="text-label-caps text-on-surface-variant uppercase">{label}</span>
        {deltaPct != null ? <DeltaBadge value={deltaPct} size="sm" /> : icon}
      </div>
      <div className="text-data-lg text-on-surface num font-bold">{value}</div>
      {hint ? <div className="text-body-sm text-on-surface-variant">{hint}</div> : null}
      {sparkline && sparkline.length > 0 ? (
        <div className="-mx-1 mt-base">
          <SparklineMini data={sparkline} width={240} height={40} />
        </div>
      ) : null}
    </Card>
  );
}
