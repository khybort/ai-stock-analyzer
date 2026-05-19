/**
 * Portfolio Analytics — mockup-driven bento.
 *
 * Surfaces:
 *  - 8/4 split: Asset Allocation donut + Risk Profile gauge w/ key metrics
 *  - Detailed Holdings DataTable
 *  - AIInsightBlock advisor recommendation
 */
import { useQuery } from '@tanstack/react-query';
import MainLayout from '@/presentation/layouts/MainLayout';
import { ApiClient } from '@/infrastructure/clients/ApiClient';
import { AuthService } from '@/infrastructure/services/AuthService';
import { PortfolioAnalyticsRepository } from '@/infrastructure/repositories/PortfolioAnalyticsRepository';
import {
  AIInsightBlock,
  Button,
  Card,
  DeltaBadge,
  DonutAllocation,
  EmptyState,
  GaugeRisk,
  MaterialIcon,
  MetricCard,
  PageHeader,
  PriceTag,
  Skeleton,
  SkeletonCard,
  StatGrid,
  Table,
  TBody,
  TD,
  TH,
  THead,
  TR,
} from '@/design-system';

interface Position {
  symbol: string;
  name: string;
  shares: number;
  value: number;
  pnlPct: number;
  weightPct: number;
  color: string;
}

const authService = new AuthService();
const apiClient = new ApiClient(
  process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000',
  authService,
);
const analyticsRepo = new PortfolioAnalyticsRepository(apiClient);

export default function PortfolioAnalyticsPage() {
  const { data: analytics, isLoading } = useQuery({
    queryKey: ['portfolio', 'analytics'],
    queryFn: () => analyticsRepo.getAnalytics(),
    staleTime: 60_000,
  });

  const { data: positions, isLoading: positionsLoading } = useQuery<Position[]>({
    queryKey: ['portfolio', 'positions'],
    queryFn: async () => {
      const res = await apiClient.instance.get('/wallet/positions');
      const rows = (res.data ?? []) as Array<Record<string, unknown>>;
      const total = rows.reduce((sum, r) => sum + Number(r.current_value ?? 0), 0) || 1;
      const colors = ['primary', 'ai-accent', 'secondary', 'tertiary', 'price-up', 'price-down'];
      return rows.map((r, i) => ({
        symbol: String(r.stock_symbol ?? ''),
        name: String(r.stock_name ?? r.stock_symbol ?? ''),
        shares: Number(r.shares ?? 0),
        value: Number(r.current_value ?? 0),
        pnlPct: Number(r.unrealized_pnl_percent ?? 0),
        weightPct: (Number(r.current_value ?? 0) / total) * 100,
        color: colors[i % colors.length],
      }));
    },
  });

  return (
    <MainLayout>
      <PageHeader
        eyebrow="Wealth"
        title="Portfolio Analytics"
        subtitle="Real-time performance and risk decomposition powered by AI."
        actions={
          <>
            <Button variant="outline" leadingIcon="file_download">
              Export
            </Button>
            <Button variant="primary" leadingIcon="auto_awesome">
              Rebalance
            </Button>
          </>
        }
      />

      <div className="mt-md grid grid-cols-1 md:grid-cols-12 gap-gutter">
        {/* Asset Allocation */}
        <Card variant="glass" padded={false} className="md:col-span-8 p-md">
          <header className="flex items-center justify-between mb-md">
            <h3 className="text-headline-sm text-on-surface">Asset Allocation</h3>
            <Button variant="ghost" size="sm" trailingIcon="expand_more">
              By Sector
            </Button>
          </header>
          {isLoading ? (
            <Skeleton className="h-72 w-full" />
          ) : analytics && analytics.allocation.length > 0 ? (
            <div className="flex flex-col lg:flex-row items-center justify-around gap-lg py-sm">
              <DonutAllocation
                segments={analytics.allocation.map((a) => ({
                  label: a.label,
                  value: a.pct,
                  color: a.color,
                }))}
                size={192}
                thickness={20}
                centerLabel="Total"
                centerValue={`$${(analytics.totalValue / 1_000_000).toFixed(2)}M`}
                centerSub={`${analytics.totalChangePct >= 0 ? '+' : ''}${analytics.totalChangePct.toFixed(2)}%`}
              />
            </div>
          ) : (
            <EmptyState
              icon="pie_chart"
              title="No allocation data"
              description="Buy some positions to see your portfolio's sector breakdown."
            />
          )}
        </Card>

        {/* Risk Profile */}
        <Card variant="glass" padded={false} className="md:col-span-4 p-md flex flex-col">
          <header className="mb-md">
            <h3 className="text-headline-sm text-on-surface">Risk Profile</h3>
            <p className="text-body-sm text-on-surface-variant">
              {analytics?.riskLabel ?? 'Pending analysis'}
            </p>
          </header>
          {isLoading ? (
            <Skeleton className="h-56 w-full" />
          ) : analytics ? (
            <GaugeRisk value={analytics.volatilityScore} label="Volatility Score" />
          ) : null}
        </Card>

        {/* Key risk metrics */}
        <div className="md:col-span-12">
          <StatGrid columns={4}>
            <MetricCard
              label="Sharpe Ratio"
              value={analytics ? analytics.sharpeRatio.toFixed(2) : '—'}
              hint="Risk-adjusted return"
              accent="primary"
            />
            <MetricCard
              label="Max Drawdown"
              value={analytics ? `${analytics.maxDrawdownPct.toFixed(2)}%` : '—'}
              accent="danger"
            />
            <MetricCard
              label="Correlation Factor"
              value={analytics ? analytics.correlationFactor.toFixed(2) : '—'}
              hint="Lower = better diversification"
            />
            <MetricCard
              label="Diversification Index"
              value={analytics ? `${analytics.diversificationIndex.toFixed(1)} / 10` : '—'}
              accent="success"
            />
          </StatGrid>
        </div>

        {/* Detailed Holdings */}
        <Card variant="glass" padded={false} className="md:col-span-12 p-0 overflow-hidden">
          <header className="px-md py-sm flex items-center justify-between border-b border-glass-border">
            <h3 className="text-headline-sm text-on-surface">Detailed Holdings</h3>
            <span className="text-label-md text-on-surface-variant">
              {analytics?.positionsCount ?? 0} positions
            </span>
          </header>
          {positionsLoading ? (
            <div className="p-md">
              <SkeletonCard />
            </div>
          ) : positions && positions.length > 0 ? (
            <Table>
              <THead>
                <TR>
                  <TH>Asset</TH>
                  <TH className="text-right">Shares</TH>
                  <TH className="text-right">Value</TH>
                  <TH className="text-right">24h Change</TH>
                  <TH className="text-right">Allocation</TH>
                </TR>
              </THead>
              <TBody>
                {positions.map((pos) => (
                  <TR key={pos.symbol} className="cursor-pointer">
                    <TD>
                      <div className="flex items-center gap-3">
                        <div
                          className="w-8 h-8 rounded-lg flex items-center justify-center text-[11px] font-bold"
                          style={{ background: `color-mix(in srgb, var(--color-${pos.color}) 18%, transparent)`, color: `var(--color-${pos.color})` }}
                        >
                          {pos.symbol.slice(0, 4)}
                        </div>
                        <div>
                          <div className="text-on-surface font-semibold">{pos.name}</div>
                          <div className="text-label-md text-on-surface-variant num">
                            {pos.symbol}
                          </div>
                        </div>
                      </div>
                    </TD>
                    <TD className="text-right num">{pos.shares.toFixed(4)}</TD>
                    <TD className="text-right">
                      <PriceTag value={pos.value} />
                    </TD>
                    <TD className="text-right">
                      <DeltaBadge value={pos.pnlPct} />
                    </TD>
                    <TD className="text-right">
                      <div className="flex items-center justify-end gap-2">
                        <div className="w-24 h-1.5 bg-surface-container-high rounded-full overflow-hidden">
                          <div
                            className="h-full rounded-full"
                            style={{
                              width: `${Math.min(100, pos.weightPct)}%`,
                              background: `var(--color-${pos.color})`,
                            }}
                          />
                        </div>
                        <span className="text-label-md num text-on-surface-variant">
                          {pos.weightPct.toFixed(1)}%
                        </span>
                      </div>
                    </TD>
                  </TR>
                ))}
              </TBody>
            </Table>
          ) : (
            <div className="p-md">
              <EmptyState
                icon="account_balance_wallet"
                title="No positions yet"
                description="Place a paper-trade order on the wallet page to populate this analytics view."
              />
            </div>
          )}
        </Card>

        {/* AI Advisor */}
        {analytics ? (
          <div className="md:col-span-12">
            <AIInsightBlock
              title="AI Advisor Recommendation"
              body={`Based on your ${analytics.riskLabel.toLowerCase()} risk profile and ${
                analytics.diversificationIndex.toFixed(1)
              }/10 diversification index, the engine flags allocation concentration as a primary risk factor. Consider rebalancing into uncorrelated sectors to reduce projected drawdown.`}
              outlook="neutral"
              confidencePct={Math.min(95, 65 + analytics.diversificationIndex * 3)}
              actions={
                <Button variant="ai" leadingIcon="auto_fix_high">
                  Suggest rebalance
                </Button>
              }
            />
          </div>
        ) : null}
      </div>
    </MainLayout>
  );
}
