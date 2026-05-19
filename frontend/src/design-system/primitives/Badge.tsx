import { forwardRef, type HTMLAttributes, type ReactNode } from 'react';
import { cn } from '../utils/cn';
import { MaterialIcon } from './MaterialIcon';

export type BadgeTone =
  | 'neutral'
  | 'primary'
  | 'success'
  | 'danger'
  | 'warning'
  | 'info'
  | 'ai'
  | 'buy'
  | 'sell'
  | 'hold';

interface BadgeProps extends HTMLAttributes<HTMLSpanElement> {
  tone?: BadgeTone;
  icon?: string;
  filled?: boolean;
  size?: 'sm' | 'md';
  children?: ReactNode;
}

const TONE: Record<BadgeTone, string> = {
  neutral:
    'bg-surface-container-high text-on-surface-variant border border-outline-variant/40',
  primary: 'bg-primary/10 text-primary border border-primary/30',
  success: 'bg-price-up/10 text-price-up border border-price-up/30',
  danger: 'bg-error/10 text-error border border-error/30',
  warning: 'bg-yellow-500/10 text-yellow-500 border border-yellow-500/30',
  info: 'bg-tertiary/10 text-tertiary border border-tertiary/30',
  ai: 'bg-ai-accent/10 text-ai-accent border border-ai-accent/30',
  buy: 'bg-price-up/10 text-price-up border border-price-up/30',
  sell: 'bg-error/10 text-error border border-error/30',
  hold: 'bg-price-flat/10 text-price-flat border border-price-flat/30',
};

const SIZE: Record<NonNullable<BadgeProps['size']>, string> = {
  sm: 'h-5 px-2 text-[10px] font-bold tracking-wider uppercase gap-1',
  md: 'h-6 px-2.5 text-[11px] font-bold tracking-wider uppercase gap-1',
};

export const Badge = forwardRef<HTMLSpanElement, BadgeProps>(function Badge(
  { tone = 'neutral', icon, filled, size = 'md', className, children, ...rest },
  ref,
) {
  return (
    <span
      ref={ref}
      className={cn(
        'inline-flex items-center rounded-full leading-none',
        SIZE[size],
        TONE[tone],
        className,
      )}
      {...rest}
    >
      {icon ? <MaterialIcon name={icon} size={size === 'sm' ? 12 : 14} filled={filled} /> : null}
      {children}
    </span>
  );
});
