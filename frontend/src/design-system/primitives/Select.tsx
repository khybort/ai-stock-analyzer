import { forwardRef, type SelectHTMLAttributes } from 'react';
import { cn } from '../utils/cn';
import { MaterialIcon } from './MaterialIcon';

interface SelectProps extends SelectHTMLAttributes<HTMLSelectElement> {
  invalid?: boolean;
}

export const Select = forwardRef<HTMLSelectElement, SelectProps>(function Select(
  { invalid, className, children, ...rest },
  ref,
) {
  return (
    <div
      className={cn(
        'flex items-center w-full rounded-lg border bg-surface-container-low pr-2',
        'px-[var(--form-control-px)] py-[var(--form-control-py)]',
        invalid
          ? 'border-error focus-within:ring-2 focus-within:ring-error/30'
          : 'border-outline-variant focus-within:border-primary focus-within:ring-2 focus-within:ring-primary/20',
        className,
      )}
    >
      <select
        ref={ref}
        aria-invalid={invalid || undefined}
        className={cn(
          'flex-1 bg-transparent border-none outline-none p-0 text-body-md text-on-surface',
          'appearance-none cursor-pointer disabled:cursor-not-allowed disabled:opacity-60',
        )}
        {...rest}
      >
        {children}
      </select>
      <MaterialIcon name="expand_more" className="text-on-surface-variant pointer-events-none" />
    </div>
  );
});
