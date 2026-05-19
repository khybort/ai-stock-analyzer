import type { ReactNode } from 'react';
import { cn } from '../utils/cn';
import { MaterialIcon } from './MaterialIcon';

interface EmptyStateProps {
  icon?: string;
  title: ReactNode;
  description?: ReactNode;
  action?: ReactNode;
  className?: string;
}

export function EmptyState({ icon = 'inventory_2', title, description, action, className }: EmptyStateProps) {
  return (
    <div
      className={cn(
        'flex flex-col items-center justify-center text-center py-xl px-md gap-sm',
        'rounded-2xl border border-dashed border-outline-variant',
        className,
      )}
    >
      <div className="h-14 w-14 rounded-full bg-surface-container-high flex items-center justify-center">
        <MaterialIcon name={icon} className="text-on-surface-variant" size={28} />
      </div>
      <h3 className="text-headline-sm text-on-surface">{title}</h3>
      {description ? (
        <p className="text-body-sm text-on-surface-variant max-w-md">{description}</p>
      ) : null}
      {action ? <div className="mt-base">{action}</div> : null}
    </div>
  );
}
