import { forwardRef, useState, type InputHTMLAttributes } from 'react';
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
  // For password inputs, render an eye toggle that flips the input type
  // between 'password' and 'text'. Form semantics stay correct (the prop
  // says password) — only the rendered widget reveals the value on demand.
  const isPassword = type === 'password';
  const [revealed, setRevealed] = useState(false);
  const effectiveType = isPassword && revealed ? 'text' : type;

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
        type={effectiveType}
        aria-invalid={invalid || undefined}
        className={cn(
          'flex-1 bg-transparent border-none outline-none p-0 text-body-md text-on-surface',
          'placeholder:text-on-surface-variant/60',
          'disabled:cursor-not-allowed disabled:opacity-60',
        )}
        {...rest}
      />
      {isPassword ? (
        <button
          type="button"
          aria-label={revealed ? 'Hide password' : 'Show password'}
          aria-pressed={revealed}
          onClick={() => setRevealed((v) => !v)}
          tabIndex={-1}
          className="text-on-surface-variant hover:text-on-surface transition-colors"
        >
          <MaterialIcon name={revealed ? 'visibility_off' : 'visibility'} size={20} />
        </button>
      ) : trailingIcon ? (
        <MaterialIcon name={trailingIcon} className="text-on-surface-variant" size={20} />
      ) : null}
    </div>
  );
});
