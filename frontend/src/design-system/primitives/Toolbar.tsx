import type { HTMLAttributes, ReactNode } from 'react';
import { cn } from '../utils/cn';

interface ToolbarProps extends HTMLAttributes<HTMLDivElement> {
  glass?: boolean;
  children?: ReactNode;
}

export function Toolbar({ glass = true, className, children, ...rest }: ToolbarProps) {
  return (
    <div
      role="toolbar"
      className={cn(
        'flex flex-wrap items-center gap-sm rounded-xl p-[var(--card-padding)]',
        glass ? 'ds-glass' : 'bg-surface-container-low border border-outline-variant',
        className,
      )}
      {...rest}
    >
      {children}
    </div>
  );
}

interface ToolbarFieldProps {
  label: ReactNode;
  children: ReactNode;
  className?: string;
}

export function ToolbarField({ label, children, className }: ToolbarFieldProps) {
  return (
    <div className={cn('flex flex-col gap-1', className)}>
      <span className="text-label-md text-on-surface-variant uppercase">{label}</span>
      {children}
    </div>
  );
}

export function ToolbarDivider() {
  return <span aria-hidden className="h-6 w-px bg-outline-variant mx-1" />;
}
