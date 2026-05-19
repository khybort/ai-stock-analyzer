import type { ReactNode } from 'react';
import { cn } from '../utils/cn';
import { Card, CardHeader, CardTitle } from '../primitives/Card';
import { IconButton } from '../primitives/IconButton';
import { MaterialIcon } from '../primitives/MaterialIcon';

interface WidgetShellProps {
  title: ReactNode;
  subtitle?: ReactNode;
  lastUpdated?: string;
  loading?: boolean;
  draggable?: boolean;
  onRefresh?: () => void;
  onConfigure?: () => void;
  onRemove?: () => void;
  variant?: 'solid' | 'glass';
  children?: ReactNode;
  className?: string;
  bodyClassName?: string;
}

export function WidgetShell({
  title,
  subtitle,
  lastUpdated,
  loading,
  draggable,
  onRefresh,
  onConfigure,
  onRemove,
  variant = 'glass',
  children,
  className,
  bodyClassName,
}: WidgetShellProps) {
  return (
    <Card variant={variant} padded={false} className={cn('flex flex-col overflow-hidden', className)}>
      <CardHeader className="px-md pt-md mb-0">
        <div className="flex items-center gap-sm flex-1 min-w-0">
          {draggable ? (
            <MaterialIcon
              name="drag_indicator"
              className="text-on-surface-variant cursor-grab"
              size={18}
            />
          ) : null}
          <div className="flex-1 min-w-0">
            <CardTitle>{title}</CardTitle>
            {subtitle ? (
              <p className="text-body-sm text-on-surface-variant truncate">{subtitle}</p>
            ) : null}
          </div>
        </div>
        <div className="flex items-center gap-1">
          {onRefresh ? (
            <IconButton
              icon={loading ? 'progress_activity' : 'refresh'}
              label="Refresh"
              size="sm"
              onClick={onRefresh}
              className={loading ? 'animate-spin' : undefined}
            />
          ) : null}
          {onConfigure ? (
            <IconButton icon="tune" label="Configure" size="sm" onClick={onConfigure} />
          ) : null}
          {onRemove ? (
            <IconButton icon="close" label="Remove" size="sm" onClick={onRemove} />
          ) : null}
        </div>
      </CardHeader>
      <div className={cn('px-md pb-md flex-1', bodyClassName)}>{children}</div>
      {lastUpdated ? (
        <div className="px-md py-2 text-label-md text-on-surface-variant border-t border-outline-variant/40">
          Last updated · {lastUpdated}
        </div>
      ) : null}
    </Card>
  );
}
