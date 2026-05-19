import { cn } from '../utils/cn';

interface ConfidenceProps {
  /** 0–100 */
  value: number;
  size?: 'sm' | 'md' | 'lg';
  showValue?: boolean;
  className?: string;
}

function tone(value: number): { ring: string; text: string; label: string } {
  if (value >= 75) return { ring: 'text-price-up', text: 'text-price-up', label: 'High' };
  if (value >= 40) return { ring: 'text-ai-accent', text: 'text-ai-accent', label: 'Moderate' };
  return { ring: 'text-price-down', text: 'text-price-down', label: 'Low' };
}

const SIZE: Record<NonNullable<ConfidenceProps['size']>, number> = {
  sm: 36,
  md: 56,
  lg: 96,
};

export function ConfidenceRing({ value, size = 'md', showValue = true, className }: ConfidenceProps) {
  const clamped = Math.max(0, Math.min(100, value));
  const dim = SIZE[size];
  const stroke = dim * 0.1;
  const r = (dim - stroke) / 2;
  const c = 2 * Math.PI * r;
  const offset = c - (clamped / 100) * c;
  const t = tone(clamped);

  return (
    <span
      role="img"
      aria-label={`Confidence ${clamped} percent (${t.label})`}
      className={cn('relative inline-flex items-center justify-center', className)}
      style={{ width: dim, height: dim }}
    >
      <svg width={dim} height={dim} className="-rotate-90">
        <circle
          cx={dim / 2}
          cy={dim / 2}
          r={r}
          fill="transparent"
          stroke="currentColor"
          strokeWidth={stroke}
          className="text-surface-container-high"
        />
        <circle
          cx={dim / 2}
          cy={dim / 2}
          r={r}
          fill="transparent"
          stroke="currentColor"
          strokeWidth={stroke}
          strokeDasharray={c}
          strokeDashoffset={offset}
          strokeLinecap="round"
          className={t.ring}
        />
      </svg>
      {showValue ? (
        <span className={cn('absolute font-bold num', t.text, size === 'sm' ? 'text-body-sm' : 'text-body-md')}>
          {Math.round(clamped)}
        </span>
      ) : null}
    </span>
  );
}

export function ConfidenceBar({ value, showValue = true, className }: ConfidenceProps) {
  const clamped = Math.max(0, Math.min(100, value));
  const t = tone(clamped);
  return (
    <div className={cn('flex flex-col gap-1', className)}>
      <div className="h-2 w-full bg-surface-container-high rounded-full overflow-hidden">
        <div
          className={cn(
            'h-full rounded-full bg-gradient-to-r',
            'from-price-down via-ai-accent to-price-up',
          )}
          style={{ width: `${clamped}%` }}
        />
      </div>
      {showValue ? (
        <div className="flex items-center justify-between text-label-md">
          <span className="text-on-surface-variant uppercase">{t.label}</span>
          <span className={cn('font-bold num', t.text)}>{clamped.toFixed(1)}%</span>
        </div>
      ) : null}
    </div>
  );
}
