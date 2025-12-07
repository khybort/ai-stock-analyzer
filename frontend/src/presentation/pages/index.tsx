/**
 * Home Page
 * Clean Architecture - Presentation Layer
 */
import { useRouter } from 'next/router';
import { useEffect } from 'react';

export default function Home() {
  const router = useRouter();

  useEffect(() => {
    // Redirect to dashboard if authenticated, otherwise to login
    // This will be implemented with auth check
    router.push('/dashboard');
  }, [router]);

  return (
    <div className="flex items-center justify-center min-h-screen">
      <div className="text-center">
        <h1 className="text-4xl font-bold mb-4">AI Stock Analyzer</h1>
        <p className="text-gray-600">Loading...</p>
      </div>
    </div>
  );
}

