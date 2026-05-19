/**
 * Thin wrapper around the design-system NavShell.
 * Preserves the historical default export so consuming pages don't change.
 */
import type { ReactNode } from 'react';
import { useRouter } from 'next/router';
import { NavShell, type NavItem } from '@/design-system/shells/NavShell';
import { Button } from '@/design-system/primitives/Button';
import Link from 'next/link';
import { useAuthStore } from '@/application/stores/authStore';
import { UserRole } from '@/domain/entities/User';
import StockSearchAutocomplete from '@/presentation/components/common/StockSearchAutocomplete';
import NotificationsPopover from '@/presentation/components/notifications/NotificationsPopover';

interface MainLayoutProps {
  children: ReactNode;
}

const NAV_ITEMS: NavItem[] = [
  { href: '/dashboard', label: 'Dashboard', icon: 'dashboard' },
  { href: '/stocks', label: 'Markets', icon: 'query_stats' },
  { href: '/watchlist', label: 'Watchlist', icon: 'bookmark' },
  { href: '/signals', label: 'AI Signals', icon: 'auto_awesome' },
  { href: '/wallet', label: 'Wallet', icon: 'account_balance_wallet' },
  { href: '/famous-portfolios', label: 'Portfolios', icon: 'pie_chart' },
  { href: '/analysis', label: 'Analysis', icon: 'description' },
  { href: '/backtest', label: 'Backtest', icon: 'science' },
  { href: '/profile/risk-profile', label: 'Risk Profile', icon: 'shield' },
  { href: '/widgets', label: 'Widgets', icon: 'widgets' },
  { href: '/schedules', label: 'Schedules', icon: 'schedule' },
  { href: '/admin', label: 'Admin', icon: 'admin_panel_settings', adminOnly: true },
];

export default function MainLayout({ children }: MainLayoutProps) {
  const router = useRouter();
  const { user, logout } = useAuthStore();
  const isAdmin = user?.role === UserRole.ADMIN;
  const isPremium = user?.role === UserRole.PREMIUM || isAdmin;

  const handleLogout = async () => {
    await logout();
    router.push('/login');
  };

  return (
    <NavShell
      brand="AI Stock Analyzer"
      navItems={NAV_ITEMS}
      isAdmin={isAdmin}
      onLogout={handleLogout}
      user={
        user
          ? {
              name: user.email?.split('@')[0],
              email: user.email,
              isPremium,
            }
          : undefined
      }
      searchSlot={
        <StockSearchAutocomplete
          placeholder="Search stocks…"
          onSelect={(stock) => router.push(`/stocks/${stock.symbol}`)}
        />
      }
      liveStatus={{ label: 'Precision Core', sublabel: 'V4.2 Active' }}
      notificationsSlot={user ? <NotificationsPopover /> : undefined}
      bottomActions={
        <Link href="/analysis/create" className="block">
          <Button variant="premium" size="md" fullWidth leadingIcon="auto_awesome">
            New Analysis
          </Button>
        </Link>
      }
    >
      {children}
    </NavShell>
  );
}
