import type { ReactNode } from 'react';
import { cn } from '../utils/cn';
import { MaterialIcon } from './MaterialIcon';

export type AlertTone = 'info' | 'success' | 'warning' | 'danger' | 'ai';

interface AlertProps {
  tone?: AlertTone;
  title?: ReactNode;
  children?: ReactNode;
  icon?: string;
  className?: string;
}

const TONE: Record<AlertTone, { wrap: string; icon: string; defaultIcon: string }> = {
  info: {
    wrap: 'bg-tertiary/10 text-on-surface border-l-4 border-tertiary',
    icon: 'text-tertiary',
    defaultIcon: 'info',
  },
  success: {
    wrap: 'bg-price-up/10 text-on-surface border-l-4 border-price-up',
    icon: 'text-price-up',
    defaultIcon: 'check_circle',
  },
  warning: {
    wrap: 'bg-yellow-500/10 text-on-surface border-l-4 border-yellow-500',
    icon: 'text-yellow-500',
    defaultIcon: 'warning',
  },
  danger: {
    wrap: 'bg-error/10 text-on-surface border-l-4 border-error',
    icon: 'text-error',
    defaultIcon: 'error',
  },
  ai: {
    wrap: 'ds-glass border-l-4 border-ai-accent shadow-ai-glow',
    icon: 'text-ai-accent',
    defaultIcon: 'auto_awesome',
  },
};

export function Alert({ tone = 'info', title, children, icon, className }: AlertProps) {
  const t = TONE[tone];
  return (
    <div className={cn('rounded-xl p-md flex gap-sm items-start', t.wrap, className)} role="alert">
      <MaterialIcon name={icon ?? t.defaultIcon} className={t.icon} filled />
      <div className="flex-1 flex flex-col gap-1">
        {title ? <h4 className="text-body-md font-bold">{title}</h4> : null}
        {children ? <div className="text-body-sm text-on-surface-variant">{children}</div> : null}
      </div>
    </div>
  );
}
