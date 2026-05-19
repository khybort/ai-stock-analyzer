import { useEffect, useRef, useState } from 'react';
import { cn } from '../utils/cn';
import { MaterialIcon } from '../primitives/MaterialIcon';

interface PriceTagProps {
  value: number;
  previous?: number;
  currency?: string;
  decimals?: number;
  size?: 'sm' | 'md' | 'lg' | 'xl';
  showArrow?: boolean;
  flash?: boolean;
  className?: string;
}

const SIZE: Record<NonNullable<PriceTagProps['size']>, string> = {
  sm: 'text-body-sm',
  md: 'text-body-md',
  lg: 'text-headline-sm',
  xl: 'text-headline-2xl',
};

function direction(value: number, previous?: number): 'up' | 'down' | 'flat' {
  if (previous == null) return 'flat';
  if (value > previous) return 'up';
  if (value < previous) return 'down';
  return 'flat';
}

const DIRECTION_COLOR = {
  up: 'text-price-up',
  down: 'text-price-down',
  flat: 'text-price-flat',
} as const;

const DIRECTION_ICON = {
  up: 'arrow_drop_up',
  down: 'arrow_drop_down',
  flat: 'horizontal_rule',
} as const;

export function PriceTag({
  value,
  previous,
  currency = 'USD',
  decimals = 2,
  size = 'md',
  showArrow = false,
  flash = false,
  className,
}: PriceTagProps) {
  const dir = direction(value, previous);
  const ref = useRef<HTMLSpanElement>(null);
  const [flashKey, setFlashKey] = useState(0);

  useEffect(() => {
    if (!flash) return;
    if (previous != null && previous !== value) {
      setFlashKey((k) => k + 1);
    }
  }, [value, previous, flash]);

  const formatted = new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency,
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  }).format(value);

  return (
    <span
      ref={ref}
      key={flashKey}
      data-flash={flash && previous != null && dir !== 'flat' ? dir : undefined}
      className={cn(
        'inline-flex items-center gap-0.5 num font-semibold rounded',
        showArrow ? DIRECTION_COLOR[dir] : 'text-on-surface',
        SIZE[size],
        className,
      )}
    >
      {showArrow ? <MaterialIcon name={DIRECTION_ICON[dir]} size={18} /> : null}
      {formatted}
    </span>
  );
}
