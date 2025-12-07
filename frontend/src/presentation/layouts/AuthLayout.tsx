/**
 * Auth Layout Component
 * Clean Architecture - Presentation Layer
 */
import { ReactNode } from 'react';
import Link from 'next/link';

interface AuthLayoutProps {
  children: ReactNode;
  title: string;
  subtitle?: string;
}

export default function AuthLayout({ children, title, subtitle }: AuthLayoutProps) {
  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50 py-12 px-4 sm:px-6 lg:px-8">
      <div className="max-w-md w-full space-y-8">
        <div>
          <Link href="/" className="flex justify-center">
            <h1 className="text-4xl font-bold text-primary-600">AI Stock Analyzer</h1>
          </Link>
          <h2 className="mt-6 text-center text-3xl font-extrabold text-gray-900">{title}</h2>
          {subtitle && <p className="mt-2 text-center text-sm text-gray-600">{subtitle}</p>}
        </div>
        <div className="bg-white py-8 px-6 shadow rounded-lg sm:px-10">{children}</div>
        <div className="text-center">
          <Link href="/login" className="text-sm text-primary-600 hover:text-primary-500">
            Already have an account? Sign in
          </Link>
          {' | '}
          <Link href="/register" className="text-sm text-primary-600 hover:text-primary-500">
            Don't have an account? Sign up
          </Link>
        </div>
      </div>
    </div>
  );
}

