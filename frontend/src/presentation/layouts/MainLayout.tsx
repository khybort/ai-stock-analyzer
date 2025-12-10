/**
 * Main Layout Component - Modern Trading Platform Design
 * Clean Architecture - Presentation Layer
 */
import { ReactNode, useState } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/router';
import { useAuthStore } from '@/application/stores/authStore';
import { UserRole } from '@/domain/entities/User';

interface MainLayoutProps {
  children: ReactNode;
}

const NavLink = ({ href, active, children }: { href: string; active: boolean; children: ReactNode }) => (
  <Link
    href={href}
    className={`inline-flex items-center px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
      active
        ? 'bg-indigo-600 text-white'
        : 'text-slate-300 hover:bg-slate-700 hover:text-white'
    }`}
  >
    {children}
  </Link>
);

export default function MainLayout({ children }: MainLayoutProps) {
  const router = useRouter();
  const { user, logout, isAuthenticated } = useAuthStore();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const handleLogout = async () => {
    await logout();
    router.push('/login');
  };

  const isAdmin = user?.role === UserRole.ADMIN;
  const isPremium = user?.role === UserRole.PREMIUM || isAdmin;
  
  const isActive = (path: string) => router.pathname === path || router.pathname.startsWith(path + '/');

  const navItems = [
    { href: '/dashboard', label: '📊 Dashboard', icon: '📊' },
    { href: '/stocks', label: '📈 Stocks', icon: '📈' },
    { href: '/watchlist', label: '⭐ Watchlist', icon: '⭐' },
    { href: '/signals', label: '🚨 Signals', icon: '🚨' },
    { href: '/wallet', label: '💰 Wallet', icon: '💰' },
    { href: '/famous-portfolios', label: '👑 Portfolios', icon: '👑' },
    { href: '/analysis', label: '🤖 Analysis', icon: '🤖' },
    { href: '/profile/risk-profile', label: '🎯 Risk Profile', icon: '🎯' },
  ];

  return (
    <div className="min-h-screen bg-slate-900">
      {/* Navigation */}
      <nav className="bg-slate-800/80 backdrop-blur-lg border-b border-slate-700/50 sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between h-16">
            {/* Logo & Main Nav */}
            <div className="flex items-center gap-8">
              <Link 
                href="/dashboard" 
                className="flex items-center gap-2 text-xl font-bold text-white"
              >
                <span className="text-2xl">📊</span>
                <span className="hidden sm:inline bg-gradient-to-r from-indigo-400 to-purple-400 bg-clip-text text-transparent">
                  AI Stock Analyzer
                </span>
              </Link>
              
              {/* Desktop Nav */}
              <div className="hidden lg:flex items-center gap-1">
                {navItems.map((item) => (
                  <NavLink key={item.href} href={item.href} active={isActive(item.href)}>
                    {item.label}
                  </NavLink>
                ))}
                
                {isAdmin && (
                  <>
                    <NavLink href="/admin" active={isActive('/admin')}>
                      ⚙️ Admin
                    </NavLink>
                    <NavLink href="/monitoring" active={isActive('/monitoring')}>
                      📡 Monitor
                    </NavLink>
                  </>
                )}
              </div>
            </div>

            {/* Right Side */}
            <div className="flex items-center gap-3">
              {/* Quick Actions */}
              <div className="hidden md:flex items-center gap-2">
                <Link
                  href="/analysis/create"
                  className="px-3 py-1.5 bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-medium rounded-lg transition-colors"
                >
                  + New Analysis
                </Link>
              </div>

              {/* User Menu */}
              <div className="flex items-center gap-3">
                <Link
                  href="/settings"
                  className="text-slate-400 hover:text-white p-2 rounded-lg hover:bg-slate-700 transition-colors"
                  title="Settings"
                >
                  ⚙️
                </Link>
                
                <Link
                  href="/profile"
                  className="flex items-center gap-2 px-3 py-1.5 bg-slate-700 hover:bg-slate-600 rounded-lg transition-colors"
                >
                  <div className="w-7 h-7 bg-indigo-600 rounded-full flex items-center justify-center text-white text-sm font-bold">
                    {user?.email?.charAt(0).toUpperCase() || 'U'}
                  </div>
                  <span className="hidden sm:inline text-sm text-white">
                    {user?.email?.split('@')[0] || 'User'}
                  </span>
                  {isPremium && (
                    <span className="px-1.5 py-0.5 text-xs font-semibold text-amber-300 bg-amber-500/20 rounded">
                      ⭐
                    </span>
                  )}
                </Link>
                
                <button
                  onClick={handleLogout}
                  className="text-slate-400 hover:text-white p-2 rounded-lg hover:bg-slate-700 transition-colors"
                  title="Logout"
                >
                  🚪
                </button>
              </div>

              {/* Mobile Menu Button */}
              <button
                onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
                className="lg:hidden p-2 text-slate-400 hover:text-white rounded-lg hover:bg-slate-700"
              >
                {mobileMenuOpen ? '✕' : '☰'}
              </button>
            </div>
          </div>
        </div>

        {/* Mobile Menu */}
        {mobileMenuOpen && (
          <div className="lg:hidden border-t border-slate-700/50 bg-slate-800/95 backdrop-blur-lg">
            <div className="px-4 py-4 space-y-2">
              {navItems.map((item) => (
                <Link
                  key={item.href}
                  href={item.href}
                  onClick={() => setMobileMenuOpen(false)}
                  className={`block px-4 py-3 rounded-lg text-sm font-medium ${
                    isActive(item.href)
                      ? 'bg-indigo-600 text-white'
                      : 'text-slate-300 hover:bg-slate-700'
                  }`}
                >
                  {item.label}
                </Link>
              ))}
              {isAdmin && (
                <>
                  <Link
                    href="/admin"
                    onClick={() => setMobileMenuOpen(false)}
                    className="block px-4 py-3 rounded-lg text-sm font-medium text-slate-300 hover:bg-slate-700"
                  >
                    ⚙️ Admin
                  </Link>
                  <Link
                    href="/monitoring"
                    onClick={() => setMobileMenuOpen(false)}
                    className="block px-4 py-3 rounded-lg text-sm font-medium text-slate-300 hover:bg-slate-700"
                  >
                    📡 Monitoring
                  </Link>
                </>
              )}
            </div>
          </div>
        )}
      </nav>

      {/* Main Content */}
      <main>{children}</main>

      {/* Footer */}
      <footer className="bg-slate-800/50 border-t border-slate-700/50 py-6 mt-12">
        <div className="max-w-7xl mx-auto px-4 text-center">
          <p className="text-slate-500 text-sm">
            AI Stock Analyzer • Real-time market data • SEC 13F filings
          </p>
        </div>
      </footer>
    </div>
  );
}
