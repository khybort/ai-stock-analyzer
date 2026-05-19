import { forwardRef, type InputHTMLAttributes } from 'react';
import { cn } from '../utils/cn';
import { MaterialIcon } from './MaterialIcon';

interface InputProps extends InputHTMLAttributes<HTMLInputElement> {
  invalid?: boolean;
  leadingIcon?: string;
  trailingIcon?: string;
}

export const Input = forwardRef<HTMLInputElement, InputProps>(function Input(
  { invalid, leadingIcon, trailingIcon, className, type = 'text', ...rest },
  ref,
) {
  return (
    <div
      className={cn(
        'flex items-center gap-sm w-full rounded-lg border bg-surface-container-low',
        'transition-colors duration-fast',
        'px-[var(--form-control-px)] py-[var(--form-control-py)]',
        invalid
          ? 'border-error focus-within:ring-2 focus-within:ring-error/30'
          : 'border-outline-variant focus-within:border-primary focus-within:ring-2 focus-within:ring-primary/20',
        className,
      )}
    >
      {leadingIcon ? (
        <MaterialIcon name={leadingIcon} className="text-on-surface-variant" size={20} />
      ) : null}
      <input
        ref={ref}
        type={type}
        aria-invalid={invalid || undefined}
        className={cn(
          'flex-1 bg-transparent border-none outline-none p-0 text-body-md text-on-surface',
          'placeholder:text-on-surface-variant/60',
          'disabled:cursor-not-allowed disabled:opacity-60',
        )}
        {...rest}
      />
      {trailingIcon ? (
        <MaterialIcon name={trailingIcon} className="text-on-surface-variant" size={20} />
      ) : null}
    </div>
  );
});
