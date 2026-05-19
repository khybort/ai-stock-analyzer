import { forwardRef, type ButtonHTMLAttributes } from 'react';
import { cn } from '../utils/cn';
import { MaterialIcon } from './MaterialIcon';

interface IconButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  icon: string;
  label: string;
  size?: 'sm' | 'md' | 'lg';
  variant?: 'ghost' | 'outline' | 'tinted';
  filled?: boolean;
}

const SIZE: Record<NonNullable<IconButtonProps['size']>, string> = {
  sm: 'h-8 w-8 [&_.material-symbols-outlined]:text-[18px]',
  md: 'h-10 w-10 [&_.material-symbols-outlined]:text-[20px]',
  lg: 'h-12 w-12 [&_.material-symbols-outlined]:text-[24px]',
};

const VARIANT: Record<NonNullable<IconButtonProps['variant']>, string> = {
  ghost: 'text-on-surface-variant hover:bg-surface-container-high hover:text-on-surface',
  outline:
    'border border-outline-variant text-on-surface hover:bg-surface-container-high',
  tinted: 'bg-surface-container-high text-on-surface hover:bg-surface-container-highest',
};

export const IconButton = forwardRef<HTMLButtonElement, IconButtonProps>(function IconButton(
  { icon, label, size = 'md', variant = 'ghost', filled, className, type = 'button', ...rest },
  ref,
) {
  return (
    <button
      ref={ref}
      type={type}
      aria-label={label}
      className={cn(
        'inline-flex items-center justify-center rounded-full ds-press',
        'transition-colors duration-fast ease-standard',
        'disabled:opacity-50 disabled:cursor-not-allowed',
        'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2 focus-visible:ring-offset-background',
        SIZE[size],
        VARIANT[variant],
        className,
      )}
      {...rest}
    >
      <MaterialIcon name={icon} filled={filled} />
    </button>
  );
});
