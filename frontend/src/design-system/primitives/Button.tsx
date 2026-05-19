import { forwardRef, type ButtonHTMLAttributes, type ReactNode } from 'react';
import { cn } from '../utils/cn';
import { MaterialIcon } from './MaterialIcon';

export type ButtonVariant =
  | 'primary'
  | 'secondary'
  | 'ghost'
  | 'outline'
  | 'destructive'
  | 'success'
  | 'ai'
  | 'premium';

export type ButtonSize = 'sm' | 'md' | 'lg' | 'icon';

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  loading?: boolean;
  leadingIcon?: string;
  trailingIcon?: string;
  fullWidth?: boolean;
  children?: ReactNode;
}

const VARIANT_CLASSES: Record<ButtonVariant, string> = {
  primary:
    'bg-primary text-on-primary hover:bg-primary-container hover:text-on-primary-container shadow-raised',
  secondary:
    'bg-surface-container-high text-on-surface hover:bg-surface-container-highest border border-outline-variant',
  ghost: 'bg-transparent text-on-surface-variant hover:bg-surface-container-high hover:text-on-surface',
  outline:
    'bg-transparent text-on-surface border border-outline-variant hover:bg-surface-container-high',
  destructive:
    'bg-error text-on-error hover:opacity-90',
  success:
    'bg-price-up text-white hover:opacity-90 shadow-raised',
  ai:
    'bg-ai-accent/15 text-ai-accent border border-ai-accent/30 hover:bg-ai-accent/25',
  premium:
    'ds-shimmer-cta text-on-primary font-bold shadow-modal',
};

const SIZE_CLASSES: Record<ButtonSize, string> = {
  sm: 'h-8 px-3 text-body-sm gap-1.5 rounded-lg',
  md: 'h-10 px-4 text-body-md gap-2 rounded-lg',
  lg: 'h-12 px-6 text-body-md gap-2 rounded-xl',
  icon: 'h-10 w-10 rounded-lg',
};

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(function Button(
  {
    variant = 'primary',
    size = 'md',
    loading = false,
    leadingIcon,
    trailingIcon,
    fullWidth,
    className,
    disabled,
    children,
    type = 'button',
    ...rest
  },
  ref,
) {
  return (
    <button
      ref={ref}
      type={type}
      disabled={disabled || loading}
      data-variant={variant}
      data-size={size}
      data-loading={loading || undefined}
      className={cn(
        'inline-flex items-center justify-center font-semibold ds-press',
        'transition-colors duration-fast ease-standard',
        'disabled:opacity-50 disabled:cursor-not-allowed disabled:pointer-events-none',
        'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2 focus-visible:ring-offset-background',
        SIZE_CLASSES[size],
        VARIANT_CLASSES[variant],
        fullWidth && 'w-full',
        className,
      )}
      {...rest}
    >
      {loading ? (
        <MaterialIcon name="progress_activity" className="animate-spin" />
      ) : leadingIcon ? (
        <MaterialIcon name={leadingIcon} size={size === 'sm' ? 16 : 18} />
      ) : null}
      {size === 'icon' && !children ? null : children}
      {trailingIcon && !loading ? (
        <MaterialIcon name={trailingIcon} size={size === 'sm' ? 16 : 18} />
      ) : null}
    </button>
  );
});
