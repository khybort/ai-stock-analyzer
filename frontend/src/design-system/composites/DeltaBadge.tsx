import { cn } from '../utils/cn';
import { MaterialIcon } from '../primitives/MaterialIcon';

interface DeltaBadgeProps {
  value: number;
  /** If true, value is treated as already in percent (e.g. 2.5 = 2.5%). */
  isPercent?: boolean;
  showIcon?: boolean;
  size?: 'sm' | 'md';
  className?: string;
}

const SIZE: Record<NonNullable<DeltaBadgeProps['size']>, string> = {
  sm: 'text-body-sm',
  md: 'text-data-md',
};

export function DeltaBadge({
  value,
  isPercent = true,
  showIcon = true,
  size = 'md',
  className,
}: DeltaBadgeProps) {
  const dir = value > 0 ? 'up' : value < 0 ? 'down' : 'flat';
  const color =
    dir === 'up' ? 'text-price-up' : dir === 'down' ? 'text-price-down' : 'text-price-flat';
  const icon = dir === 'up' ? 'trending_up' : dir === 'down' ? 'trending_down' : 'trending_flat';
  const sign = value > 0 ? '+' : '';
  const formatted = isPercent
    ? `${sign}${value.toFixed(2)}%`
    : new Intl.NumberFormat('en-US', { maximumFractionDigits: 2, signDisplay: 'auto' }).format(
        value,
      );

  return (
    <span
      className={cn(
        'inline-flex items-center gap-1 font-bold num',
        SIZE[size],
        color,
        className,
      )}
    >
      {showIcon ? <MaterialIcon name={icon} size={size === 'sm' ? 14 : 16} /> : null}
      {formatted}
    </span>
  );
}
