/**
 * Thin wrapper around the design-system AuthShell.
 * Preserves the historical default export so consuming pages don't change.
 */
import type { ReactNode } from 'react';
import Link from 'next/link';
import { AuthShell } from '@/design-system/shells/AuthShell';

interface AuthLayoutProps {
  children: ReactNode;
  title: string;
  subtitle?: string;
}

export default function AuthLayout({ children, title, subtitle }: AuthLayoutProps) {
  return (
    <AuthShell
      title={title}
      subtitle={subtitle}
      brand="AI Stock Analyzer"
      footer={
        <>
          <Link href="/login" className="text-primary hover:underline">
            Sign in
          </Link>
          {' · '}
          <Link href="/register" className="text-primary hover:underline">
            Create account
          </Link>
        </>
      }
    >
      {children}
    </AuthShell>
  );
}
