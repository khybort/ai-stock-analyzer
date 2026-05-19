/**
 * Famous Portfolios — curated investor + ETF universe from SEC 13F + Yahoo.
 *
 * Renders every portfolio the backend returns, including those whose
 * upstream fetch failed (rendered as "Unavailable" placeholders with a
 * retry button) so the universe size on screen always matches the
 * configured list rather than silently shrinking under rate limits.
 */
import { useEffect, useMemo, useState } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/router';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import MainLayout from '@/presentation/layouts/MainLayout';
import { useAuth } from '@/presentation/hooks/useAuth';
import { ApiClient } from '@/infrastructure/clients/ApiClient';
import { AuthService } from '@/infrastructure/services/AuthService';
import {
  Badge,
  Button,
  Card,
  DeltaBadge,
  Dialog,
  EmptyState,
  Input,
  MaterialIcon,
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

interface Holding {
  symbol?: string;
  name: string;
  weightPercent: number;
  shares?: number;
  value?: number;
  currentPrice?: number;
  dailyChangePercent?: number;
  sector?: string;
}

interface Portfolio {
  id: number;
  name: string;
  manager: string | null;
  description: string;
  strategy: string;
  type: '13f' | 'etf' | string;
  status: 'available' | 'unavailable';
  error?: string;
  holdingsCount: number;
  holdings: Holding[];
  dailyReturnPercent?: number;
  totalValue?: number;
  filingDate?: string;
  dataSource?: string;
  lastUpdated?: string;
}

function transformHolding(data: any): Holding {
  return {
    symbol: data.symbol ?? undefined,
    name: data.name,
    weightPercent: parseFloat(data.weight_percent ?? '0'),
    shares: data.shares != null ? Number(data.shares) : undefined,
    value: data.value != null ? Number(data.value) : undefined,
    currentPrice: data.current_price != null ? parseFloat(data.current_price) : undefined,
    dailyChangePercent:
      data.daily_change_percent != null ? parseFloat(data.daily_change_percent) : undefined,
    sector: data.sector ?? undefined,
  };
}

function transformPortfolio(data: any): Portfolio {
  return {
    id: data.id,
    name: data.name,
    manager: data.manager ?? null,
    description: data.description ?? '',
    strategy: data.strategy ?? '',
    type: data.type ?? (data.manager ? '13f' : 'etf'),
    status: (data.status as 'available' | 'unavailable') ?? 'available',
    error: data.error ?? undefined,
    holdingsCount: Number(data.holdings_count ?? 0),
    holdings: (data.holdings || []).map(transformHolding),
    dailyReturnPercent:
      data.daily_return_percent != null ? parseFloat(data.daily_return_percent) : undefined,
    totalValue: data.total_value != null ? Number(data.total_value) : undefined,
    filingDate: data.filing_date ?? undefined,
    dataSource: data.data_source ?? undefined,
    lastUpdated: data.last_updated ?? undefined,
  };
}

function formatCompact(value?: number | null): string {
  if (value == null || !Number.isFinite(value)) return '—';
  const abs = Math.abs(value);
  if (abs >= 1e12) return `$${(value / 1e12).toFixed(2)}T`;
  if (abs >= 1e9) return `$${(value / 1e9).toFixed(2)}B`;
  if (abs >= 1e6) return `$${(value / 1e6).toFixed(2)}M`;
  if (abs >= 1e3) return `$${(value / 1e3).toFixed(1)}K`;
  return new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' }).format(value);
}

function PortfolioCard({
  portfolio,
  onOpen,
}: {
  portfolio: Portfolio;
  onOpen: () => void;
}) {
  const isEtf = portfolio.type === 'etf';
  return (
    <Card variant="glass" padded={false} className="p-md flex flex-col gap-sm">
      <header className="flex items-start justify-between gap-sm">
        <div className="min-w-0">
          <h3 className="text-headline-sm text-on-surface truncate">{portfolio.name}</h3>
          <p className="text-body-sm text-on-surface-variant truncate">
            {portfolio.manager ?? portfolio.strategy ?? 'ETF'}
          </p>
        </div>
        <Badge tone={isEtf ? 'primary' : 'ai'} filled>
          {isEtf ? 'ETF' : '13F'}
        </Badge>
      </header>

      <StatGrid columns={2}>
        <MetricCard
          variant="soft"
          label="Total Value"
          value={formatCompact(portfolio.totalValue)}
        />
        <MetricCard
          variant="soft"
          label="Holdings"
          value={portfolio.holdingsCount.toLocaleString()}
          deltaPct={portfolio.dailyReturnPercent}
        />
      </StatGrid>

      <Card variant="outlined" padded={false} className="p-sm">
        <p className="text-label-md text-on-surface-variant mb-1">Top Holdings</p>
        {portfolio.holdings.length > 0 ? (
          <Table>
            <TBody>
              {portfolio.holdings.slice(0, 5).map((h, idx) => (
                <TR key={`${h.symbol ?? h.name}-${idx}`}>
                  <TD>
                    {h.symbol ? (
                      <Link
                        href={`/stocks/${h.symbol}`}
                        className="text-primary font-semibold hover:underline"
                        onClick={(e) => e.stopPropagation()}
                      >
                        {h.symbol}
                      </Link>
                    ) : (
                      <span className="text-on-surface-variant text-body-sm">{h.name.slice(0, 16)}</span>
                    )}
                  </TD>
                  <TD className="text-right num text-on-surface-variant text-body-sm">
                    {h.weightPercent.toFixed(1)}%
                  </TD>
                  <TD className="text-right num text-on-surface text-body-sm">
                    {formatCompact(h.value)}
                  </TD>
                </TR>
              ))}
            </TBody>
          </Table>
        ) : (
          <p className="text-body-sm text-on-surface-variant">No holdings reported.</p>
        )}
      </Card>

      <div className="flex items-center justify-between text-label-md text-on-surface-variant">
        <span>
          {portfolio.dataSource ?? 'External'}
          {portfolio.filingDate ? ` · ${portfolio.filingDate}` : ''}
        </span>
        <Button variant="ghost" size="sm" trailingIcon="arrow_forward" onClick={onOpen}>
          Details
        </Button>
      </div>
    </Card>
  );
}

function PortfolioCardUnavailable({
  portfolio,
  onRetry,
  retrying,
}: {
  portfolio: Portfolio;
  onRetry: () => void;
  retrying: boolean;
}) {
  return (
    <Card variant="outlined" padded={false} className="p-md flex flex-col gap-sm opacity-80">
      <header className="flex items-start justify-between gap-sm">
        <div className="min-w-0">
          <h3 className="text-headline-sm text-on-surface-variant truncate">{portfolio.name}</h3>
          <p className="text-body-sm text-on-surface-variant truncate">
            {portfolio.manager ?? portfolio.strategy ?? 'ETF'}
          </p>
        </div>
        <Badge tone="warning" icon="cloud_off">
          Unavailable
        </Badge>
      </header>
      <p className="text-body-sm text-on-surface-variant">
        {portfolio.error ?? 'Data temporarily unavailable from the upstream provider.'}
      </p>
      <div className="flex justify-end">
        <Button
          variant="ghost"
          size="sm"
          leadingIcon="refresh"
          loading={retrying}
          onClick={onRetry}
        >
          Retry
        </Button>
      </div>
    </Card>
  );
}

export default function FamousPortfoliosPage() {
  useAuth('/login');
  const router = useRouter();
  const queryClient = useQueryClient();

  const [selectedPortfolio, setSelectedPortfolio] = useState<Portfolio | null>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [debouncedSearch, setDebouncedSearch] = useState('');

  // Curated universe (server-driven, includes Unavailable placeholders).
  const portfoliosQuery = useQuery<Portfolio[]>({
    queryKey: ['portfolios', 'famous'],
    queryFn: async () => {
      const response = await apiClient.instance.get('/portfolios/famous');
      return response.data.map(transformPortfolio);
    },
    staleTime: 5 * 60_000,
  });

  // Investor search (manual lookup beyond the curated list).
  useEffect(() => {
    const t = setTimeout(() => setDebouncedSearch(searchQuery), 400);
    return () => clearTimeout(t);
  }, [searchQuery]);

  const searchResultsQuery = useQuery<Array<{ cik?: string; name: string; type?: string }>>({
    queryKey: ['portfolios', 'search', debouncedSearch],
    queryFn: async () => {
      const response = await apiClient.instance.get(
        `/portfolios/search?q=${encodeURIComponent(debouncedSearch)}`,
      );
      return response.data;
    },
    enabled: debouncedSearch.length >= 2,
    staleTime: 60_000,
  });

  const refetchMutation = useMutation({
    mutationFn: async () => {
      await queryClient.invalidateQueries({ queryKey: ['portfolios', 'famous'] });
    },
  });

  const portfolios = portfoliosQuery.data ?? [];
  const totalAum = useMemo(
    () => portfolios.reduce((acc, p) => acc + (p.totalValue ?? 0), 0),
    [portfolios],
  );
  const available = portfolios.filter((p) => p.status === 'available');
  const unavailable = portfolios.filter((p) => p.status === 'unavailable');

  // Client-side filter — name/manager substring.
  const visiblePortfolios = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return portfolios;
    return portfolios.filter((p) =>
      `${p.name} ${p.manager ?? ''} ${p.strategy ?? ''}`.toLowerCase().includes(q),
    );
  }, [portfolios, searchQuery]);

  return (
    <MainLayout>
      <PageHeader
        eyebrow="Investor Research"
        title="Famous Portfolios"
        subtitle="Real holdings from SEC 13F filings and ETF data — curated universe of 15 portfolios."
        actions={
          <Button
            variant="outline"
            leadingIcon="refresh"
            onClick={() => refetchMutation.mutate()}
            loading={portfoliosQuery.isFetching}
          >
            Refresh
          </Button>
        }
      />

      <StatGrid columns={4} className="mt-md">
        <MetricCard
          label="Total Portfolios"
          value={portfolios.length}
          hint="Curated 13F + ETF universe"
        />
        <MetricCard
          label="Combined AUM"
          value={formatCompact(totalAum)}
          accent="success"
        />
        <MetricCard
          label="Available"
          value={available.length}
          hint={portfolios.length ? `of ${portfolios.length}` : undefined}
        />
        <MetricCard
          label="Unavailable"
          value={unavailable.length}
          accent={unavailable.length > 0 ? 'danger' : 'none'}
          hint={unavailable.length > 0 ? 'Upstream rate-limit or error' : 'All sources healthy'}
        />
      </StatGrid>

      {/* Investor search */}
      <Card variant="glass" padded={false} className="mt-md p-md">
        <div className="flex items-center justify-between mb-sm">
          <div className="flex items-center gap-2">
            <MaterialIcon name="search" className="text-on-surface-variant" />
            <h3 className="text-headline-sm text-on-surface">Search investors</h3>
          </div>
          <span className="text-label-md text-on-surface-variant">
            Filters curated list above · type 2+ chars for SEC search
          </span>
        </div>
        <Input
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          placeholder="Vanguard, BlackRock, Renaissance…"
        />
        {searchResultsQuery.isFetching && (
          <div className="mt-sm">
            <Skeleton className="h-10 w-full" />
          </div>
        )}
        {searchResultsQuery.data && searchResultsQuery.data.length > 0 && (
          <div className="mt-sm flex flex-col gap-1 max-h-60 overflow-y-auto">
            {searchResultsQuery.data.map((r, idx) => (
              <button
                key={`${r.cik ?? r.name}-${idx}`}
                type="button"
                onClick={() => r.cik && router.push(`/portfolio/${r.cik}`)}
                className="flex items-center justify-between rounded-lg px-3 py-2 hover:bg-surface-container-high text-left"
              >
                <div>
                  <p className="text-on-surface text-body-sm font-semibold">{r.name}</p>
                  <p className="text-on-surface-variant text-label-md">
                    {r.type ?? 'institution'}
                    {r.cik ? ` · CIK ${r.cik}` : ''}
                  </p>
                </div>
                <MaterialIcon name="arrow_forward" className="text-on-surface-variant" />
              </button>
            ))}
          </div>
        )}
      </Card>

      {/* Portfolio grid */}
      {portfoliosQuery.isLoading ? (
        <div className="mt-md grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-gutter">
          {Array.from({ length: 6 }).map((_, i) => (
            <Skeleton key={i} className="h-80 w-full" />
          ))}
        </div>
      ) : visiblePortfolios.length > 0 ? (
        <div className="mt-md grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-gutter">
          {visiblePortfolios.map((p) =>
            p.status === 'unavailable' ? (
              <PortfolioCardUnavailable
                key={p.id}
                portfolio={p}
                retrying={refetchMutation.isPending || portfoliosQuery.isFetching}
                onRetry={() => refetchMutation.mutate()}
              />
            ) : (
              <PortfolioCard key={p.id} portfolio={p} onOpen={() => setSelectedPortfolio(p)} />
            ),
          )}
        </div>
      ) : (
        <div className="mt-md">
          <EmptyState
            icon="folder_open"
            title="No portfolios match your filter"
            description={
              searchQuery
                ? 'Try a different keyword or clear the search.'
                : 'No portfolios available. Pull-to-refresh or check back shortly.'
            }
          />
        </div>
      )}

      {/* Detail dialog */}
      <Dialog
        open={selectedPortfolio !== null}
        onClose={() => setSelectedPortfolio(null)}
        size="xl"
        title={selectedPortfolio?.name}
        description={selectedPortfolio?.manager ?? selectedPortfolio?.strategy ?? undefined}
      >
        {selectedPortfolio && (
          <div className="flex flex-col gap-md">
            {selectedPortfolio.description && (
              <p className="text-body-sm text-on-surface-variant">
                {selectedPortfolio.description}
              </p>
            )}
            <StatGrid columns={3}>
              <MetricCard
                variant="soft"
                label="Holdings"
                value={selectedPortfolio.holdingsCount}
              />
              <MetricCard
                variant="soft"
                label="Total Value"
                value={formatCompact(selectedPortfolio.totalValue)}
                accent={
                  (selectedPortfolio.dailyReturnPercent ?? 0) >= 0 ? 'success' : 'danger'
                }
              />
              <MetricCard
                variant="soft"
                label="Daily Return"
                value={
                  selectedPortfolio.dailyReturnPercent != null
                    ? `${selectedPortfolio.dailyReturnPercent >= 0 ? '+' : ''}${selectedPortfolio.dailyReturnPercent.toFixed(2)}%`
                    : '—'
                }
              />
            </StatGrid>

            <Card variant="outlined" padded={false} className="p-0 max-h-[420px] overflow-y-auto">
              <Table>
                <THead>
                  <TR>
                    <TH>Symbol</TH>
                    <TH>Name</TH>
                    <TH className="text-right">Weight</TH>
                    <TH className="text-right">Price</TH>
                    <TH className="text-right">Daily</TH>
                  </TR>
                </THead>
                <TBody>
                  {selectedPortfolio.holdings.map((h, idx) => (
                    <TR
                      key={`${h.symbol ?? h.name}-${idx}`}
                      className="cursor-pointer"
                      onClick={() => {
                        if (h.symbol) {
                          router.push(`/stocks/${h.symbol}`);
                          setSelectedPortfolio(null);
                        }
                      }}
                    >
                      <TD>
                        {h.symbol ? (
                          <span className="text-primary font-semibold">{h.symbol}</span>
                        ) : (
                          <span className="text-on-surface-variant">—</span>
                        )}
                      </TD>
                      <TD className="text-body-sm text-on-surface-variant">{h.name}</TD>
                      <TD className="text-right num text-on-surface">
                        {h.weightPercent.toFixed(2)}%
                      </TD>
                      <TD className="text-right num text-on-surface-variant">
                        {h.currentPrice != null ? formatCompact(h.currentPrice) : '—'}
                      </TD>
                      <TD className="text-right">
                        {h.dailyChangePercent != null ? (
                          <DeltaBadge value={h.dailyChangePercent} size="sm" />
                        ) : (
                          '—'
                        )}
                      </TD>
                    </TR>
                  ))}
                </TBody>
              </Table>
            </Card>

            <div className="text-label-md text-on-surface-variant">
              {selectedPortfolio.dataSource ?? 'External source'}
              {selectedPortfolio.filingDate ? ` · Filed ${selectedPortfolio.filingDate}` : ''}
              {selectedPortfolio.lastUpdated
                ? ` · Updated ${new Date(selectedPortfolio.lastUpdated).toLocaleString()}`
                : ''}
            </div>
          </div>
        )}
      </Dialog>
    </MainLayout>
  );
}
