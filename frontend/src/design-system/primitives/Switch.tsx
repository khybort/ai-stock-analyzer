import { forwardRef, type InputHTMLAttributes } from 'react';
import { cn } from '../utils/cn';

interface SwitchProps extends Omit<InputHTMLAttributes<HTMLInputElement>, 'type'> {
  label?: string;
}

export const Switch = forwardRef<HTMLInputElement, SwitchProps>(function Switch(
  { label, className, ...rest },
  ref,
) {
  return (
    <label className={cn('inline-flex items-center gap-sm cursor-pointer', className)}>
      <span className="relative inline-flex">
        <input ref={ref} type="checkbox" className="peer sr-only" {...rest} />
        <span
          className={cn(
            'h-6 w-11 rounded-full bg-surface-container-high border border-outline-variant',
            'transition-colors duration-base',
            'peer-checked:bg-primary peer-checked:border-primary',
            'peer-focus-visible:ring-2 peer-focus-visible:ring-primary peer-focus-visible:ring-offset-2 peer-focus-visible:ring-offset-background',
          )}
        />
        <span
          aria-hidden
          className={cn(
            'pointer-events-none absolute left-0.5 top-0.5 h-5 w-5 rounded-full bg-on-primary shadow-raised',
            'transition-transform duration-base',
            'peer-checked:translate-x-5',
          )}
        />
      </span>
      {label ? <span className="text-body-sm text-on-surface">{label}</span> : null}
    </label>
  );
});
