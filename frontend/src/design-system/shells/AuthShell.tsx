import Link from 'next/link';
import type { ReactNode } from 'react';
import { cn } from '../utils/cn';

interface AuthShellProps {
  title: ReactNode;
  subtitle?: ReactNode;
  children: ReactNode;
  footer?: ReactNode;
  brand?: ReactNode;
  className?: string;
}

export function AuthShell({
  title,
  subtitle,
  children,
  footer,
  brand = 'AuraStock AI',
  className,
}: AuthShellProps) {
  return (
    <div className="min-h-screen flex items-center justify-center ds-mesh-bg px-md py-xl">
      <div className={cn('w-full max-w-md flex flex-col gap-md', className)}>
        <div className="text-center flex flex-col gap-base">
          <Link
            href="/"
            className="text-headline-lg font-bold text-primary tracking-tight"
          >
            {brand}
          </Link>
          <h1 className="text-headline-md text-on-surface">{title}</h1>
          {subtitle ? <p className="text-body-sm text-on-surface-variant">{subtitle}</p> : null}
        </div>
        <div className="ds-glass rounded-2xl p-md flex flex-col gap-md">{children}</div>
        {footer ? <div className="text-center text-body-sm text-on-surface-variant">{footer}</div> : null}
      </div>
    </div>
  );
}
