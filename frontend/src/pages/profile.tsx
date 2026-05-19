/**
 * Profile — account overview, portfolio snapshot, change password.
 * Migrated to the design system to match dashboard / wallet / portfolios.
 */
import { useState } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/router';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import MainLayout from '@/presentation/layouts/MainLayout';
import { useAuth } from '@/presentation/hooks/useAuth';
import { useAuthStore } from '@/application/stores/authStore';
import { ApiClient } from '@/infrastructure/clients/ApiClient';
import { AuthService } from '@/infrastructure/services/AuthService';
import { notificationService } from '@/infrastructure/services/NotificationService';
import {
  Badge,
  Button,
  Card,
  EmptyState,
  FormField,
  Input,
  MetricCard,
  PageHeader,
  Skeleton,
  StatGrid,
  Table,
  TBody,
  TD,
  TH,
  THead,
  TR,
} from '@/design-system';

const authService = new AuthService();
const apiClient = new ApiClient(
  process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000',
  authService,
);

interface PortfolioSummary {
  totalValue: number;
  cashBalance: number;
  positionsValue: number;
  totalPnl: number;
  totalPnlPercent: number;
  dailyPnl: number;
  dailyPnlPercent: number;
  weeklyPnl: number;
  weeklyPnlPercent: number;
  positionsCount: number;
  winningPositions: number;
  losingPositions: number;
}

interface Position {
  id: number;
  stockSymbol: string;
  stockName: string;
  shares: number;
  averageCost: number;
  currentPrice?: number;
  currentValue?: number;
  unrealizedPnl?: number;
  unrealizedPnlPercent?: number;
}

function transformPortfolio(data: any): PortfolioSummary {
  return {
    totalValue: parseFloat(data.total_value ?? '0'),
    cashBalance: parseFloat(data.cash_balance ?? '0'),
    positionsValue: parseFloat(data.positions_value ?? '0'),
    totalPnl: parseFloat(data.total_pnl ?? '0'),
    totalPnlPercent: parseFloat(data.total_pnl_percent ?? '0'),
    dailyPnl: parseFloat(data.daily_pnl ?? '0'),
    dailyPnlPercent: parseFloat(data.daily_pnl_percent ?? '0'),
    weeklyPnl: parseFloat(data.weekly_pnl ?? '0'),
    weeklyPnlPercent: parseFloat(data.weekly_pnl_percent ?? '0'),
    positionsCount: Number(data.positions_count ?? 0),
    winningPositions: Number(data.winning_positions ?? 0),
    losingPositions: Number(data.losing_positions ?? 0),
  };
}

function transformPosition(data: any): Position {
  return {
    id: data.id,
    stockSymbol: data.stock_symbol,
    stockName: data.stock_name,
    shares: parseFloat(data.shares),
    averageCost: parseFloat(data.average_cost),
    currentPrice: data.current_price != null ? parseFloat(data.current_price) : undefined,
    currentValue: data.current_value != null ? parseFloat(data.current_value) : undefined,
    unrealizedPnl: data.unrealized_pnl != null ? parseFloat(data.unrealized_pnl) : undefined,
    unrealizedPnlPercent:
      data.unrealized_pnl_percent != null ? parseFloat(data.unrealized_pnl_percent) : undefined,
  };
}

function formatCurrency(n: number) {
  return new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' }).format(n);
}

export default function ProfilePage() {
  useAuth('/login');
  const router = useRouter();
  const queryClient = useQueryClient();
  const { user, logout } = useAuthStore();

  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');

  const portfolioQuery = useQuery<PortfolioSummary>({
    queryKey: ['portfolio', 'summary'],
    queryFn: async () => {
      const response = await apiClient.instance.get('/wallet/portfolio/summary');
      return transformPortfolio(response.data);
    },
    refetchInterval: 30_000,
  });

  const positionsQuery = useQuery<Position[]>({
    queryKey: ['positions'],
    queryFn: async () => {
      const response = await apiClient.instance.get('/wallet/positions');
      return response.data.map(transformPosition);
    },
    refetchInterval: 15_000,
  });

  const changePasswordMutation = useMutation({
    mutationFn: async (body: { current_password: string; new_password: string }) => {
      await apiClient.instance.post('/auth/change-password', body);
    },
    onSuccess: () => {
      notificationService.success('Password updated');
      setCurrentPassword('');
      setNewPassword('');
      setConfirmPassword('');
    },
    onError: (err: any) => {
      const detail = err?.response?.data?.detail;
      notificationService.error(
        typeof detail === 'string' ? detail : 'Could not change password',
      );
    },
  });

  const passwordsMatch = newPassword.length > 0 && newPassword === confirmPassword;
  const newPasswordValid = newPassword.length >= 8;
  const canSubmitPassword =
    currentPassword.length > 0 &&
    newPasswordValid &&
    passwordsMatch &&
    !changePasswordMutation.isPending;

  const handlePasswordSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!canSubmitPassword) return;
    if (currentPassword === newPassword) {
      notificationService.error('New password must differ from current');
      return;
    }
    changePasswordMutation.mutate({
      current_password: currentPassword,
      new_password: newPassword,
    });
  };

  const handleLogout = async () => {
    await logout();
    queryClient.clear();
    router.push('/login');
  };

  const portfolio = portfolioQuery.data;
  const positions = positionsQuery.data ?? [];

  return (
    <MainLayout>
      <PageHeader
        eyebrow="Account"
        title="Profile"
        subtitle={user?.email ?? 'Manage your account, portfolio overview, and credentials.'}
        actions={
          <div className="flex items-center gap-sm">
            <Badge tone={user?.role === 'admin' ? 'ai' : 'neutral'} filled>
              {(user?.role ?? 'free').toUpperCase()}
            </Badge>
            <Link href="/settings">
              <Button variant="outline" leadingIcon="settings">
                Settings
              </Button>
            </Link>
            <Button variant="ghost" leadingIcon="logout" onClick={handleLogout}>
              Sign out
            </Button>
          </div>
        }
      />

      <StatGrid columns={4} className="mt-md">
        <MetricCard
          label="Total Value"
          value={portfolio ? formatCurrency(portfolio.totalValue) : '—'}
          hint={
            portfolio
              ? `Cash ${formatCurrency(portfolio.cashBalance)} · Positions ${formatCurrency(portfolio.positionsValue)}`
              : undefined
          }
        />
        <MetricCard
          label="Unrealized P/L"
          value={portfolio ? formatCurrency(portfolio.totalPnl) : '—'}
          accent={
            portfolio?.totalPnl == null ? 'none' : portfolio.totalPnl >= 0 ? 'success' : 'danger'
          }
          deltaPct={portfolio?.totalPnlPercent}
        />
        <MetricCard
          label="Today"
          value={portfolio ? formatCurrency(portfolio.dailyPnl) : '—'}
          accent={
            portfolio?.dailyPnl == null ? 'none' : portfolio.dailyPnl >= 0 ? 'success' : 'danger'
          }
          deltaPct={portfolio?.dailyPnlPercent}
        />
        <MetricCard
          label="Positions"
          value={portfolio?.positionsCount ?? 0}
          hint={
            portfolio
              ? `${portfolio.winningPositions}↑ · ${portfolio.losingPositions}↓`
              : undefined
          }
        />
      </StatGrid>

      <div className="mt-md grid grid-cols-1 xl:grid-cols-3 gap-gutter">
        <Card variant="glass" padded={false} className="p-md xl:col-span-2">
          <div className="flex items-baseline justify-between mb-sm">
            <h3 className="text-headline-sm text-on-surface">Open Positions</h3>
            <Link href="/wallet" className="text-label-md text-primary hover:underline">
              Manage in wallet →
            </Link>
          </div>
          {positionsQuery.isLoading ? (
            <Skeleton className="h-40 w-full" />
          ) : positions.length > 0 ? (
            <Table>
              <THead>
                <TR>
                  <TH>Symbol</TH>
                  <TH className="text-right">Shares</TH>
                  <TH className="text-right">Avg Cost</TH>
                  <TH className="text-right">Current</TH>
                  <TH className="text-right">P/L</TH>
                </TR>
              </THead>
              <TBody>
                {positions.map((p) => {
                  const tone =
                    (p.unrealizedPnl ?? 0) >= 0 ? 'text-price-up' : 'text-price-down';
                  return (
                    <TR
                      key={p.id}
                      className="cursor-pointer"
                      onClick={() => router.push(`/stocks/${p.stockSymbol}`)}
                    >
                      <TD>
                        <div className="text-primary font-semibold">{p.stockSymbol}</div>
                        <div className="text-label-md text-on-surface-variant">
                          {p.stockName}
                        </div>
                      </TD>
                      <TD className="text-right num text-on-surface">
                        {p.shares.toLocaleString()}
                      </TD>
                      <TD className="text-right num text-on-surface-variant">
                        {formatCurrency(p.averageCost)}
                      </TD>
                      <TD className="text-right num text-on-surface">
                        {p.currentPrice != null ? formatCurrency(p.currentPrice) : '—'}
                      </TD>
                      <TD className={`text-right num font-semibold ${tone}`}>
                        {p.unrealizedPnl != null
                          ? `${p.unrealizedPnl >= 0 ? '+' : ''}${formatCurrency(p.unrealizedPnl)}`
                          : '—'}
                        {p.unrealizedPnlPercent != null && (
                          <div className={`text-label-md ${tone}`}>
                            {p.unrealizedPnlPercent >= 0 ? '+' : ''}
                            {p.unrealizedPnlPercent.toFixed(2)}%
                          </div>
                        )}
                      </TD>
                    </TR>
                  );
                })}
              </TBody>
            </Table>
          ) : (
            <EmptyState
              icon="account_balance_wallet"
              title="No open positions"
              description="Buy a stock from the markets page to start tracking P/L here."
              action={
                <Link href="/stocks">
                  <Button variant="primary" size="sm" leadingIcon="trending_up">
                    Browse stocks
                  </Button>
                </Link>
              }
            />
          )}
        </Card>

        <Card variant="glass" padded={false} className="p-md">
          <h3 className="text-headline-sm text-on-surface mb-sm">Change password</h3>
          <p className="text-body-sm text-on-surface-variant mb-md">
            Use at least 8 characters. Sessions already in progress remain valid until they
            expire — sign out manually on other devices if needed.
          </p>
          <form className="flex flex-col gap-sm" onSubmit={handlePasswordSubmit}>
            <FormField label="Current password" htmlFor="current-password">
              {() => (
                <Input
                  id="current-password"
                  type="password"
                  autoComplete="current-password"
                  value={currentPassword}
                  onChange={(e) => setCurrentPassword(e.target.value)}
                />
              )}
            </FormField>
            <FormField
              label="New password"
              htmlFor="new-password"
              hint="Minimum 8 characters"
              error={
                newPassword.length > 0 && !newPasswordValid
                  ? 'Must be at least 8 characters'
                  : undefined
              }
            >
              {() => (
                <Input
                  id="new-password"
                  type="password"
                  autoComplete="new-password"
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                />
              )}
            </FormField>
            <FormField
              label="Confirm new password"
              htmlFor="confirm-password"
              error={
                confirmPassword.length > 0 && !passwordsMatch
                  ? 'Passwords do not match'
                  : undefined
              }
            >
              {() => (
                <Input
                  id="confirm-password"
                  type="password"
                  autoComplete="new-password"
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                />
              )}
            </FormField>
            <Button
              type="submit"
              variant="primary"
              fullWidth
              disabled={!canSubmitPassword}
              loading={changePasswordMutation.isPending}
              leadingIcon="lock_reset"
            >
              Update password
            </Button>
          </form>
        </Card>
      </div>

      <Card variant="glass" padded={false} className="p-md mt-md">
        <h3 className="text-headline-sm text-on-surface mb-sm">Quick links</h3>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-sm">
          <Link href="/wallet">
            <Button variant="secondary" fullWidth leadingIcon="account_balance_wallet">
              Wallet
            </Button>
          </Link>
          <Link href="/signals">
            <Button variant="secondary" fullWidth leadingIcon="auto_awesome">
              Signals
            </Button>
          </Link>
          <Link href="/famous-portfolios">
            <Button variant="secondary" fullWidth leadingIcon="pie_chart">
              Portfolios
            </Button>
          </Link>
          <Link href="/analysis/create">
            <Button variant="secondary" fullWidth leadingIcon="psychology">
              New analysis
            </Button>
          </Link>
        </div>
      </Card>
    </MainLayout>
  );
}
