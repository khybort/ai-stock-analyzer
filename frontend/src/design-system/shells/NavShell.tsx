import Link from 'next/link';
import { useRouter } from 'next/router';
import { useEffect, useState, type ReactNode } from 'react';
import { cn } from '../utils/cn';
import { MaterialIcon } from '../primitives/MaterialIcon';
import { IconButton } from '../primitives/IconButton';
import { Avatar } from '../primitives/Avatar';
import { Input } from '../primitives/Input';
import { useDesignSystem } from '../providers/ThemeProvider';

export interface NavItem {
  href: string;
  label: string;
  icon: string;
  badge?: string;
  adminOnly?: boolean;
}

interface NavShellProps {
  brand?: ReactNode;
  navItems: NavItem[];
  bottomActions?: ReactNode;
  user?: { name?: string; email?: string; avatarUrl?: string; isPremium?: boolean };
  showSearch?: boolean;
  searchPlaceholder?: string;
  onSearch?: (q: string) => void;
  /** Render a custom search component (e.g. autocomplete) in place of the
   * default input. When provided, `showSearch`/`searchPlaceholder`/`onSearch`
   * are ignored. */
  searchSlot?: ReactNode;
  liveStatus?: { label: string; sublabel?: string };
  topRight?: ReactNode;
  onLogout?: () => void;
  isAdmin?: boolean;
  children: ReactNode;
}

export function NavShell({
  brand = 'AuraStock AI',
  navItems,
  bottomActions,
  user,
  showSearch = true,
  searchPlaceholder = 'Search markets...',
  onSearch,
  searchSlot,
  liveStatus,
  topRight,
  onLogout,
  isAdmin,
  children,
}: NavShellProps) {
  const router = useRouter();
  const { theme, toggleTheme, density, toggleDensity } = useDesignSystem();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [query, setQuery] = useState('');

  // Auto-close the mobile drawer whenever the route changes — covers nav-link
  // taps and search-autocomplete selections (which navigate via router.push).
  useEffect(() => {
    const close = () => setMobileOpen(false);
    router.events.on('routeChangeStart', close);
    return () => router.events.off('routeChangeStart', close);
  }, [router.events]);

  const isActive = (href: string) =>
    router.pathname === href || router.pathname.startsWith(href + '/');

  const filteredNav = navItems.filter((item) => !item.adminOnly || isAdmin);

  return (
    <div className="min-h-screen ds-mesh-bg">
      {/* Top bar */}
      <header
        className={cn(
          'fixed top-0 left-0 right-0 z-50 h-16',
          'ds-glass border-b border-glass-border',
          'flex items-center justify-between px-md',
        )}
      >
        <div className="flex items-center gap-md">
          <button
            type="button"
            aria-label="Toggle navigation"
            aria-expanded={mobileOpen}
            onClick={() => setMobileOpen((v) => !v)}
            className="md:hidden text-on-surface-variant hover:text-primary"
          >
            <MaterialIcon name={mobileOpen ? 'close' : 'menu'} />
          </button>
          <Link
            href="/dashboard"
            className="text-headline-sm font-bold tracking-tight text-primary"
          >
            {brand}
          </Link>
          {searchSlot ? (
            <div className="hidden md:block w-72">{searchSlot}</div>
          ) : showSearch ? (
            <div className="hidden md:block w-64">
              <Input
                leadingIcon="search"
                placeholder={searchPlaceholder}
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') onSearch?.(query);
                }}
              />
            </div>
          ) : null}
        </div>

        <div className="flex items-center gap-sm">
          {topRight}
          {liveStatus ? (
            <div className="hidden lg:flex items-center gap-sm px-3 py-1.5 rounded-full ds-glass">
              <span className="w-2 h-2 rounded-full bg-price-up ds-pulse-live" />
              <div className="flex flex-col text-right leading-tight">
                <span className="text-[10px] text-on-surface-variant uppercase tracking-widest font-bold">
                  {liveStatus.label}
                </span>
                {liveStatus.sublabel ? (
                  <span className="text-label-md text-primary font-bold">
                    {liveStatus.sublabel}
                  </span>
                ) : null}
              </div>
            </div>
          ) : null}
          <IconButton
            icon={theme === 'dark' ? 'light_mode' : 'dark_mode'}
            label={`Switch to ${theme === 'dark' ? 'light' : 'dark'} theme`}
            onClick={toggleTheme}
            size="sm"
          />
          <IconButton
            icon={density === 'comfortable' ? 'density_medium' : 'density_small'}
            label={`Switch to ${density === 'comfortable' ? 'compact' : 'comfortable'} density`}
            onClick={toggleDensity}
            size="sm"
          />
          <IconButton icon="notifications" label="Notifications" size="sm" />
          {user ? (
            <Link
              href="/profile"
              className="flex items-center gap-2 px-2 py-1 rounded-full hover:bg-surface-container-high transition-colors"
            >
              <Avatar src={user.avatarUrl} name={user.name ?? user.email ?? 'User'} size="sm" ring />
              {user.isPremium ? (
                <span className="hidden sm:inline-flex items-center gap-1 text-label-md text-ai-accent">
                  <MaterialIcon name="workspace_premium" size={14} filled /> Pro
                </span>
              ) : null}
            </Link>
          ) : null}
        </div>
      </header>

      {/* Sidebar */}
      <aside
        className={cn(
          'fixed left-0 top-16 bottom-0 z-40 w-64 ds-glass-strong border-r border-glass-border',
          'hidden md:flex flex-col py-md',
        )}
        aria-label="Primary navigation"
      >
        <nav className="flex-1 px-3 space-y-1 overflow-y-auto">
          {filteredNav.map((item) => {
            const active = isActive(item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                aria-current={active ? 'page' : undefined}
                className={cn(
                  'flex items-center gap-sm px-3 py-2.5 rounded-lg ds-press',
                  'transition-colors duration-fast',
                  active
                    ? 'bg-primary-container text-on-primary-container font-semibold'
                    : 'text-on-surface-variant hover:bg-surface-container-high hover:text-on-surface',
                )}
              >
                <MaterialIcon name={item.icon} filled={active} size={20} />
                <span className="text-body-md">{item.label}</span>
                {item.badge ? (
                  <span className="ml-auto text-label-md text-ai-accent font-bold">
                    {item.badge}
                  </span>
                ) : null}
              </Link>
            );
          })}
        </nav>
        <div className="mt-auto px-3 space-y-1 pt-md border-t border-glass-border">
          {bottomActions}
          {onLogout ? (
            <button
              type="button"
              onClick={onLogout}
              className="w-full flex items-center gap-sm px-3 py-2 rounded-lg text-on-surface-variant hover:text-error transition-colors"
            >
              <MaterialIcon name="logout" size={18} />
              <span className="text-body-md">Logout</span>
            </button>
          ) : null}
        </div>
      </aside>

      {/* Mobile drawer */}
      {mobileOpen ? (
        <div
          className="fixed inset-0 z-40 md:hidden bg-background/70 backdrop-blur-sm"
          onClick={() => setMobileOpen(false)}
        >
          <aside
            className="absolute left-0 top-16 bottom-0 w-72 ds-glass-strong border-r border-glass-border p-md overflow-y-auto"
            onClick={(e) => e.stopPropagation()}
          >
            {searchSlot ? (
              <div className="mb-md">{searchSlot}</div>
            ) : showSearch ? (
              <div className="mb-md">
                <Input
                  leadingIcon="search"
                  placeholder={searchPlaceholder}
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter') {
                      onSearch?.(query);
                      setMobileOpen(false);
                    }
                  }}
                />
              </div>
            ) : null}
            <nav className="flex flex-col gap-1">
              {filteredNav.map((item) => (
                <Link
                  key={item.href}
                  href={item.href}
                  onClick={() => setMobileOpen(false)}
                  className={cn(
                    'flex items-center gap-sm px-3 py-2.5 rounded-lg',
                    isActive(item.href)
                      ? 'bg-primary-container text-on-primary-container font-semibold'
                      : 'text-on-surface-variant hover:bg-surface-container-high',
                  )}
                >
                  <MaterialIcon name={item.icon} size={20} />
                  <span className="text-body-md">{item.label}</span>
                </Link>
              ))}
            </nav>
          </aside>
        </div>
      ) : null}

      {/* Main */}
      <main className="md:ml-64 pt-24 px-md md:px-lg pb-xl max-w-container-max mx-auto">
        {children}
      </main>
    </div>
  );
}
