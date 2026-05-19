/**
 * Dashboard — Market Intelligence hero page.
 *
 * Composition follows the approved design-system mockup:
 *  - PageHeader with eyebrow + market-status meta
 *  - 3-column market indices bento (MetricCard + SparklineMini)
 *  - 8/4 split: watchlist DataTable + AIInsightBlock OR AI Signals feed
 *  - SectorHeatmap below
 */
import { useEffect, useMemo } from 'react';
import Link from 'next/link';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import MainLayout from '@/presentation/layouts/MainLayout';
import { ApiClient } from '@/infrastructure/clients/ApiClient';
import { AuthService } from '@/infrastructure/services/AuthService';
import { MarketRepository } from '@/infrastructure/repositories/MarketRepository';
import { NewsRepository } from '@/infrastructure/repositories/NewsRepository';
import {
  AIInsightBlock,
  Badge,
  Button,
  Card,
  ChartLegendItem,
  DeltaBadge,
  EmptyState,
  MaterialIcon,
  MetricCard,
  PageHeader,
  PriceTag,
  SectorHeatmap,
  SignalCard,
  Skeleton,
  SkeletonCard,
  SparklineMini,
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
const marketRepo = new MarketRepository(apiClient);
const newsRepo = new NewsRepository(apiClient);

interface Signal {
  id: number;
  stockSymbol: string;
  signalType: 'BUY' | 'SELL' | 'HOLD' | 'STRONG_BUY' | 'STRONG_SELL' | string;
  strength: number;
  confidence: number;
  reasoning?: string;
  priceTarget?: number;
}

interface WatchlistRow {
  symbol: string;
  name: string;
  sector?: string;
  price: number;
  changePct: number;
  marketCap?: string;
}

function formatCompactCurrency(value: number): string {
  if (!Number.isFinite(value)) return '—';
  if (Math.abs(value) >= 1e12) return `$${(value / 1e12).toFixed(2)}T`;
  if (Math.abs(value) >= 1e9) return `$${(value / 1e9).toFixed(2)}B`;
  if (Math.abs(value) >= 1e6) return `$${(value / 1e6).toFixed(2)}M`;
  return new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' }).format(value);
}

function formatIndexValue(value: number): string {
  return new Intl.NumberFormat('en-US', { maximumFractionDigits: 2 }).format(value);
}

export default function DashboardPage() {
  const queryClient = useQueryClient();

  // Live signal push — subscribe to backend WS and invalidate the signals
  // query when a new signal_generated event arrives. Falls back gracefully
  // when WS isn't reachable (the 30s polling on the same query covers it).
  useEffect(() => {
    let cancelled = false;
    let ws: WebSocket | null = null;

    const connect = async () => {
      const token = await authService.getAccessToken();
      if (!token || cancelled) return;
      const wsBase =
        process.env.NEXT_PUBLIC_WS_URL ||
        (process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000').replace(/^http/, 'ws');
      try {
        ws = new WebSocket(`${wsBase}/ws?token=${encodeURIComponent(token)}`);
        ws.onmessage = (ev) => {
          try {
            const msg = JSON.parse(ev.data);
            const eventName = msg.event || msg.type;
            if (eventName === 'signal_generated' || eventName === 'news_signal') {
              queryClient.invalidateQueries({ queryKey: ['signals', 'feed'] });
            }
          } catch {
            // ignore malformed messages
          }
        };
        ws.onerror = () => {
          // Silent — polling backstop keeps dashboard fresh
        };
      } catch {
        // WS unavailable — polling backstop is sufficient
      }
    };
    connect();

    return () => {
      cancelled = true;
      ws?.close();
    };
  }, [queryClient]);

  const { data: indices, isLoading: indicesLoading } = useQuery({
    queryKey: ['market', 'indices'],
    queryFn: () => marketRepo.indices(),
    refetchInterval: 60_000,
  });

  const { data: summary, isLoading: summaryLoading } = useQuery({
    queryKey: ['market', 'intelligence-summary'],
    queryFn: () => marketRepo.intelligenceSummary(),
    refetchInterval: 5 * 60_000,
  });

  const { data: sectors, isLoading: sectorsLoading } = useQuery({
    queryKey: ['market', 'sector-health'],
    queryFn: () => marketRepo.sectorHealth(),
    refetchInterval: 60_000,
  });

  const { data: signals, isLoading: signalsLoading } = useQuery<Signal[]>({
    queryKey: ['signals', 'feed'],
    queryFn: async () => {
      const res = await apiClient.instance.get('/portfolios/signals?limit=6');
      const strong = (res.data?.strong_signals || []) as Array<Record<string, unknown>>;
      const recent = (res.data?.recent_signals || []) as Array<Record<string, unknown>>;
      const map = (rows: Array<Record<string, unknown>>): Signal[] =>
        rows.map((s) => ({
          id: Number(s.id ?? 0),
          stockSymbol: String(s.stock_symbol ?? s.symbol ?? ''),
          signalType: String(s.signal_type ?? 'HOLD'),
          strength: Number(s.strength ?? 0),
          confidence: Number(s.confidence ?? 0),
          reasoning: s.reasoning ? String(s.reasoning) : undefined,
          priceTarget: s.price_target != null ? Number(s.price_target) : undefined,
        }));
      return [...map(strong), ...map(recent)].slice(0, 6);
    },
    refetchInterval: 30_000,
  });

  const { data: newsPulse, isLoading: newsPulseLoading } = useQuery({
    queryKey: ['news', 'pulse', 24],
    queryFn: () => newsRepo.getPulse(24, 4),
    refetchInterval: 5 * 60_000,
    retry: false,
  });

  const { data: watchlist, isLoading: watchlistLoading } = useQuery<WatchlistRow[]>({
    queryKey: ['watchlist', 'dashboard'],
    queryFn: async () => {
      try {
        const res = await apiClient.instance.get('/watchlist');
        const rows = (res.data?.items ?? res.data ?? []) as Array<Record<string, unknown>>;
        return rows.slice(0, 6).map((r) => ({
          symbol: String(r.symbol ?? r.stock_symbol ?? ''),
          name: String(r.name ?? r.stock_name ?? r.symbol ?? ''),
          sector: r.sector ? String(r.sector) : undefined,
          price: Number(r.current_price ?? r.price ?? 0),
          changePct: Number(r.change_percent ?? r.change_pct ?? 0),
          marketCap: r.market_cap ? formatCompactCurrency(Number(r.market_cap)) : undefined,
        }));
      } catch {
        return [];
      }
    },
  });

  const heatmapCells = useMemo(
    () =>
      (sectors ?? []).slice(0, 8).map((s, i) => ({
        label: s.sector,
        changePct: s.changePct,
        span: (i === 0 ? 2 : 1) as 1 | 2,
      })),
    [sectors],
  );

  return (
    <MainLayout>
      <PageHeader
        eyebrow="Smart Engine Overview"
        title="Market Intelligence"
        subtitle="Real-time recursive analysis of global markets. AI-driven sentiment and rotation signals refreshed continuously."
        actions={
          <>
            <Button variant="outline" leadingIcon="file_download">
              Export Report
            </Button>
            <Link href="/analysis/create">
              <Button variant="primary" leadingIcon="add">
                New Analysis
              </Button>
            </Link>
          </>
        }
      />

      {/* Market Indices */}
      <section aria-label="Market indices" className="mt-md grid grid-cols-1 md:grid-cols-3 gap-gutter">
        {indicesLoading
          ? Array.from({ length: 3 }).map((_, i) => <SkeletonCard key={i} />)
          : (indices ?? []).map((idx) => (
              <MetricCard
                key={idx.symbol}
                label={idx.name}
                value={formatIndexValue(idx.value)}
                deltaPct={idx.changePct}
                hint={`${idx.symbol} · ${idx.change >= 0 ? '+' : ''}${idx.change.toFixed(2)}`}
                sparkline={idx.sparkline.length > 0 ? idx.sparkline : undefined}
                accent={idx.changePct > 0 ? 'success' : idx.changePct < 0 ? 'danger' : 'none'}
              />
            ))}
      </section>

      {/* AI Summary hero */}
      <section className="mt-md">
        {summaryLoading ? (
          <SkeletonCard />
        ) : summary ? (
          <AIInsightBlock
            title={summary.headline}
            body={summary.body}
            confidencePct={summary.confidencePct}
            outlook={
              summary.sentimentScore > 0.2
                ? 'bullish'
                : summary.sentimentScore < -0.2
                  ? 'bearish'
                  : 'neutral'
            }
            modelVersion={summary.phase}
            actions={
              <Link href="/analysis">
                <Button variant="ai" size="sm">
                  Open Analyst View
                </Button>
              </Link>
            }
          />
        ) : null}
      </section>

      {/* Watchlist + Signals + Heatmap grid */}
      <section className="mt-md grid grid-cols-1 lg:grid-cols-12 gap-gutter">
        <Card variant="glass" padded={false} className="lg:col-span-8 p-0 overflow-hidden">
          <div className="flex items-center justify-between px-md py-sm border-b border-glass-border">
            <h3 className="text-headline-sm text-on-surface">Watchlist Performance</h3>
            <Link
              href="/watchlist"
              className="text-label-md text-primary inline-flex items-center gap-1 hover:underline"
            >
              View full table
              <MaterialIcon name="arrow_forward" size={16} />
            </Link>
          </div>
          {watchlistLoading ? (
            <div className="p-md">
              <Skeleton className="h-10 w-full mb-2" />
              <Skeleton className="h-10 w-full mb-2" />
              <Skeleton className="h-10 w-full" />
            </div>
          ) : watchlist && watchlist.length > 0 ? (
            <Table>
              <THead>
                <TR>
                  <TH>Asset</TH>
                  <TH className="text-right">Price</TH>
                  <TH className="text-right">24h Change</TH>
                  <TH className="text-right">Market Cap</TH>
                  <TH className="text-right">Trend</TH>
                </TR>
              </THead>
              <TBody>
                {watchlist.map((row) => (
                  <TR key={row.symbol} className="cursor-pointer">
                    <TD>
                      <Link href={`/stocks/${row.symbol}`} className="flex items-center gap-3">
                        <div className="w-9 h-9 rounded-lg bg-surface-container-high text-primary font-bold flex items-center justify-center text-[11px]">
                          {row.symbol.slice(0, 4)}
                        </div>
                        <div>
                          <div className="text-on-surface font-semibold">{row.name}</div>
                          <div className="text-label-md text-on-surface-variant">
                            {row.sector ?? row.symbol}
                          </div>
                        </div>
                      </Link>
                    </TD>
                    <TD className="text-right">
                      <PriceTag value={row.price} decimals={2} />
                    </TD>
                    <TD className="text-right">
                      <DeltaBadge value={row.changePct} />
                    </TD>
                    <TD className="text-right num text-on-surface-variant">
                      {row.marketCap ?? '—'}
                    </TD>
                    <TD className="text-right">
                      <MaterialIcon
                        name={
                          row.changePct > 0
                            ? 'trending_up'
                            : row.changePct < 0
                              ? 'trending_down'
                              : 'trending_flat'
                        }
                        className={
                          row.changePct > 0
                            ? 'text-price-up'
                            : row.changePct < 0
                              ? 'text-price-down'
                              : 'text-price-flat'
                        }
                      />
                    </TD>
                  </TR>
                ))}
              </TBody>
            </Table>
          ) : (
            <div className="p-md">
              <EmptyState
                icon="bookmark"
                title="Your watchlist is empty"
                description="Add stocks to your watchlist to track their real-time performance here."
                action={
                  <Link href="/stocks">
                    <Button variant="primary" size="sm" leadingIcon="add">
                      Browse stocks
                    </Button>
                  </Link>
                }
              />
            </div>
          )}
        </Card>

        <aside className="lg:col-span-4 flex flex-col gap-gutter">
          <Card variant="glass" padded={false} className="p-md">
            <div className="flex items-center justify-between mb-md">
              <h3 className="text-headline-sm text-on-surface flex items-center gap-2">
                <MaterialIcon name="sensors" className="text-primary" /> AI Signals
              </h3>
              <span className="w-2 h-2 rounded-full bg-price-up ds-pulse-live" aria-label="Live" />
            </div>
            {signalsLoading ? (
              <div className="space-y-2">
                <Skeleton className="h-14 w-full" />
                <Skeleton className="h-14 w-full" />
                <Skeleton className="h-14 w-full" />
              </div>
            ) : signals && signals.length > 0 ? (
              <div className="space-y-sm">
                {signals.slice(0, 5).map((sig) => (
                  <SignalCard
                    key={sig.id}
                    type={
                      sig.signalType.includes('BUY')
                        ? 'buy'
                        : sig.signalType.includes('SELL')
                          ? 'sell'
                          : 'neutral'
                    }
                    symbol={sig.stockSymbol}
                    title={sig.reasoning?.split(/[.!?]/)[0] ?? `${sig.signalType} signal`}
                    score={sig.confidence ? sig.confidence.toFixed(2) : undefined}
                    target={sig.priceTarget?.toFixed(2)}
                  />
                ))}
                <Link href="/signals" className="block">
                  <Button variant="ghost" fullWidth>
                    Configure alerts
                  </Button>
                </Link>
              </div>
            ) : (
              <EmptyState
                icon="auto_awesome"
                title="No signals yet"
                description="Run an AI analysis or set up a schedule to start receiving signals."
              />
            )}
          </Card>

          <Card variant="glass" padded={false} className="p-md">
            <div className="flex items-center justify-between mb-md">
              <h3 className="text-headline-sm text-on-surface flex items-center gap-2">
                <MaterialIcon name="newspaper" className="text-primary" /> News Pulse
              </h3>
              {newsPulse && (
                <Badge
                  tone={
                    newsPulse.sentiment === 'bullish'
                      ? 'success'
                      : newsPulse.sentiment === 'bearish'
                        ? 'danger'
                        : 'neutral'
                  }
                  filled
                >
                  {newsPulse.sentiment.toUpperCase()}
                </Badge>
              )}
            </div>
            {newsPulseLoading ? (
              <Skeleton className="h-32 w-full" />
            ) : newsPulse && newsPulse.total > 0 ? (
              <div className="flex flex-col gap-sm">
                <div className="grid grid-cols-3 gap-2 text-center">
                  <div>
                    <p className="text-headline-sm font-bold text-price-up">{newsPulse.counts.positive}</p>
                    <p className="text-label-md text-on-surface-variant">Positive</p>
                  </div>
                  <div>
                    <p className="text-headline-sm font-bold text-on-surface">{newsPulse.counts.neutral}</p>
                    <p className="text-label-md text-on-surface-variant">Neutral</p>
                  </div>
                  <div>
                    <p className="text-headline-sm font-bold text-price-down">{newsPulse.counts.negative}</p>
                    <p className="text-label-md text-on-surface-variant">Negative</p>
                  </div>
                </div>
                {newsPulse.recentArticles.length > 0 && (
                  <ul className="flex flex-col gap-2 pt-sm border-t border-outline-variant/40">
                    {newsPulse.recentArticles.slice(0, 4).map((a) => (
                      <li key={a.id}>
                        <a
                          href={a.url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="text-body-sm text-on-surface hover:text-primary line-clamp-2"
                          title={a.source}
                        >
                          {a.title}
                        </a>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            ) : (
              <EmptyState
                icon="newspaper"
                title="No news yet"
                description="Add stocks to your watchlist — news will be fetched in the background."
              />
            )}
          </Card>

          <Card variant="glass" padded={false} className="p-md">
            <h3 className="text-headline-sm text-on-surface mb-md">Sector Health</h3>
            {sectorsLoading ? (
              <Skeleton className="h-40 w-full" />
            ) : heatmapCells.length > 0 ? (
              <SectorHeatmap cells={heatmapCells} />
            ) : (
              <EmptyState icon="grid_view" title="No sector data" />
            )}
          </Card>
        </aside>
      </section>

      {/* Legend strip */}
      <div className="mt-md flex items-center gap-md justify-end text-on-surface-variant">
        <ChartLegendItem color="price-up" label="Bullish" muted />
        <ChartLegendItem color="price-down" label="Bearish" muted />
        <ChartLegendItem color="ai-accent" label="AI signal" muted />
      </div>

      <StatGrid columns={4} className="mt-md sr-only">
        {/* Visual stat grid intentionally hidden — kept for SR descriptive landmarks */}
      </StatGrid>
    </MainLayout>
  );
}
