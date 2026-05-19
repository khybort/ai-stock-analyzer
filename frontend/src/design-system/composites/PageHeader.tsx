import type { ReactNode } from 'react';
import { cn } from '../utils/cn';

interface PageHeaderProps {
  eyebrow?: ReactNode;
  title: ReactNode;
  subtitle?: ReactNode;
  actions?: ReactNode;
  meta?: ReactNode;
  className?: string;
}

export function PageHeader({ eyebrow, title, subtitle, actions, meta, className }: PageHeaderProps) {
  return (
    <header className={cn('flex flex-col gap-sm md:flex-row md:items-end md:justify-between', className)}>
      <div className="flex flex-col gap-1">
        {eyebrow ? (
          <span className="text-label-caps text-ai-accent uppercase tracking-widest">
            {eyebrow}
          </span>
        ) : null}
        <h1 className="text-headline-2xl text-on-surface tracking-tight">{title}</h1>
        {subtitle ? (
          <p className="text-body-lg text-on-surface-variant max-w-3xl">{subtitle}</p>
        ) : null}
        {meta ? <div className="mt-base">{meta}</div> : null}
      </div>
      {actions ? <div className="flex flex-wrap items-center gap-sm">{actions}</div> : null}
    </header>
  );
}
