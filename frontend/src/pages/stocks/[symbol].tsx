/**
 * Stock Detail — composes the design-system Stock Detail mockup.
 *
 * Surfaces: header (logo/name/symbol + live PriceTag + delta), range-tab
 * ChartFrame, AI Predictive Analysis block, right-rail Trade Execution
 * panel + Market Stats (fundamentals) + News headlines.
 */
import { useMemo, useState } from 'react';
import { useRouter } from 'next/router';
import dynamic from 'next/dynamic';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import MainLayout from '@/presentation/layouts/MainLayout';
import { ApiClient } from '@/infrastructure/clients/ApiClient';
import { AuthService } from '@/infrastructure/services/AuthService';
import { StockRepository } from '@/infrastructure/repositories/StockRepository';
import { WatchlistRepository } from '@/infrastructure/repositories/WatchlistRepository';
import { AIPredictionRepository } from '@/infrastructure/repositories/AIPredictionRepository';
import { NewsRepository } from '@/infrastructure/repositories/NewsRepository';
import { notificationService } from '@/infrastructure/services/NotificationService';
import type { StockDetail } from '@/domain/entities/Stock';
import {
  AIInsightBlock,
  Alert,
  Badge,
  Button,
  Card,
  ChartFrame,
  DeltaBadge,
  EmptyState,
  FormField,
  IconButton,
  Input,
  MaterialIcon,
  MetricCard,
  PageHeader,
  PriceTag,
  Skeleton,
  SkeletonCard,
  StatGrid,
} from '@/design-system';

const PriceChart = dynamic(() => import('./components/PriceChart'), {
  loading: () => <Skeleton className="w-full h-[380px]" />,
  ssr: false,
});

const authService = new AuthService();
const apiClient = new ApiClient(
  process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000',
  authService,
);
const stockRepository = new StockRepository(apiClient);
const watchlistRepository = new WatchlistRepository(apiClient);
const aiPredictionRepository = new AIPredictionRepository(apiClient);
const newsRepository = new NewsRepository(apiClient);

const RANGES = [
  { id: '1d', label: '1D', interval: '5m' },
  { id: '5d', label: '5D', interval: '15m' },
  { id: '1mo', label: '1M', interval: '1d' },
  { id: '6mo', label: '6M', interval: '1d' },
  { id: 'ytd', label: 'YTD', interval: '1d' },
  { id: '1y', label: 'MAX', interval: '1d' },
] as const;

type RangeId = (typeof RANGES)[number]['id'];

function formatCompact(value?: number): string {
  if (value == null || !Number.isFinite(value)) return '—';
  if (Math.abs(value) >= 1e12) return `${(value / 1e12).toFixed(2)}T`;
  if (Math.abs(value) >= 1e9) return `${(value / 1e9).toFixed(2)}B`;
  if (Math.abs(value) >= 1e6) return `${(value / 1e6).toFixed(2)}M`;
  return new Intl.NumberFormat('en-US', { maximumFractionDigits: 2 }).format(value);
}

export default function StockDetailPage() {
  const router = useRouter();
  const { symbol } = router.query;
  const sym = typeof symbol === 'string' ? symbol.toUpperCase() : '';
  const queryClient = useQueryClient();

  const [range, setRange] = useState<RangeId>('1mo');
  const [side, setSide] = useState<'buy' | 'sell'>('buy');
  const [shares, setShares] = useState<number>(10);

  const { data: detail, isLoading, error } = useQuery<StockDetail>({
    queryKey: ['stockDetail', sym, range],
    enabled: Boolean(sym),
    queryFn: () =>
      stockRepository.getDetail(sym, {
        includeAnalysis: true,
        includeRecommendation: true,
        includeHistory: true,
        historyPeriod: range,
      }),
    staleTime: 30_000,
  });

  const { data: prediction } = useQuery({
    queryKey: ['ai-prediction', sym],
    enabled: Boolean(sym),
    queryFn: () => aiPredictionRepository.getPrediction(sym),
    staleTime: 5 * 60_000,
  });

  const { data: news, isLoading: newsLoading } = useQuery({
    queryKey: ['news', 'symbol', sym],
    enabled: Boolean(sym),
    queryFn: () => newsRepository.getForSymbol(sym, 6),
    staleTime: 5 * 60_000,
  });

  const refreshNews = useMutation({
    mutationFn: () => newsRepository.triggerFetch(sym, true),
    onSuccess: () => {
      notificationService.success('Fetching latest news…');
      setTimeout(() => queryClient.invalidateQueries({ queryKey: ['news', 'symbol', sym] }), 4000);
    },
  });

  const { data: isInWatchlist, refetch: refetchWatchlist } = useQuery<boolean>({
    queryKey: ['watchlist', detail?.id],
    enabled: Boolean(detail?.id),
    queryFn: () => watchlistRepository.checkWatchlist(detail!.id),
  });

  const addToWatchlist = useMutation({
    mutationFn: (stockId: number) => watchlistRepository.addToWatchlist(stockId),
    onSuccess: () => {
      notificationService.success('Added to watchlist');
      refetchWatchlist();
    },
  });

  const removeFromWatchlist = useMutation({
    mutationFn: (stockId: number) => watchlistRepository.removeFromWatchlist(stockId),
    onSuccess: () => {
      notificationService.success('Removed from watchlist');
      refetchWatchlist();
    },
  });

  const placeOrder = useMutation({
    mutationFn: async () => {
      const endpoint = side === 'buy' ? '/wallet/buy' : '/wallet/sell';
      // Backend's TradeRequest expects `stock_symbol`, not `symbol`.
      const response = await apiClient.instance.post(endpoint, {
        stock_symbol: sym,
        shares,
      });
      return response.data;
    },
    onSuccess: () => {
      notificationService.success(`${side === 'buy' ? 'Buy' : 'Sell'} order placed`);
      queryClient.invalidateQueries({ queryKey: ['stockDetail', sym] });
    },
    onError: (err: { response?: { data?: { detail?: string } } }) => {
      notificationService.error(err?.response?.data?.detail ?? 'Order failed');
    },
  });

  const price = detail?.currentPrice?.price ?? 0;
  const change = detail?.priceChange24h ?? 0;
  const changePct = detail?.priceChangePercent24h ?? 0;
  const estimatedCost = useMemo(() => price * shares, [price, shares]);

  if (error) {
    return (
      <MainLayout>
        <Alert tone="danger" title="Unable to load stock">
          {String((error as Error).message ?? 'Unknown error')}
        </Alert>
      </MainLayout>
    );
  }

  return (
    <MainLayout>
      <PageHeader
        eyebrow={detail ? `${detail.exchange ?? 'NASDAQ'} · ${detail.sector ?? 'Equity'}` : undefined}
        title={
          <span className="flex items-center gap-md">
            <span className="w-12 h-12 rounded-xl bg-surface-container-high text-primary font-bold flex items-center justify-center text-body-md">
              {sym.slice(0, 4)}
            </span>
            <span>{detail?.name ?? sym}</span>
          </span>
        }
        subtitle={
          detail ? (
            <span className="flex items-center gap-md">
              <PriceTag value={price} size="xl" />
              <DeltaBadge value={changePct} />
              <span className="text-body-sm text-on-surface-variant">
                {change >= 0 ? '+' : ''}
                {change.toFixed(2)} · Updated{' '}
                {detail.updatedAt ? new Date(detail.updatedAt).toLocaleTimeString() : '—'}
              </span>
            </span>
          ) : isLoading ? (
            <Skeleton className="w-64 h-10" />
          ) : null
        }
        actions={
          detail ? (
            <>
              <Button
                variant={isInWatchlist ? 'secondary' : 'outline'}
                leadingIcon={isInWatchlist ? 'bookmark' : 'bookmark_add'}
                onClick={() =>
                  isInWatchlist
                    ? removeFromWatchlist.mutate(detail.id)
                    : addToWatchlist.mutate(detail.id)
                }
              >
                {isInWatchlist ? 'In watchlist' : 'Add to watchlist'}
              </Button>
              <Button variant="primary" leadingIcon="auto_awesome">
                Run analysis
              </Button>
            </>
          ) : null
        }
      />

      <div className="mt-md grid grid-cols-1 xl:grid-cols-12 gap-gutter">
        {/* Main column — chart + AI insight */}
        <div className="xl:col-span-8 flex flex-col gap-gutter">
          <ChartFrame
            title="Price"
            ranges={RANGES.map(({ id, label }) => ({ id, label }))}
            activeRange={range}
            onRangeChange={(id) => setRange(id as RangeId)}
            height={420}
            loading={isLoading}
            empty={!isLoading && (!detail?.historicalPrices || detail.historicalPrices.length === 0)}
          >
            {detail && detail.historicalPrices && detail.historicalPrices.length > 0 ? (
              <PriceChart
                data={detail.historicalPrices.map((p) => ({
                  date: p.timestamp.slice(0, 10),
                  price: p.close ?? p.price,
                  open: p.open,
                  high: p.high,
                  low: p.low,
                  close: p.close,
                  volume: p.volume,
                }))}
                height={420}
                priceChange={detail.priceChangePercent24h ?? 0}
              />
            ) : null}
          </ChartFrame>

          {prediction ? (
            <AIInsightBlock
              title={`AI Predictive Analysis · ${prediction.outlook[0]?.toUpperCase()}${prediction.outlook.slice(1)} outlook`}
              body={prediction.reasoning}
              outlook={prediction.outlook}
              confidencePct={prediction.confidencePct}
              horizonDays={prediction.horizonDays}
              modelVersion={prediction.modelVersion}
              actions={
                <>
                  <Button variant="ai" size="sm">
                    Execute plan
                  </Button>
                  <Button variant="ghost" size="sm">
                    Ignore signal
                  </Button>
                </>
              }
            />
          ) : (
            <SkeletonCard />
          )}

          <StatGrid columns={3}>
            <MetricCard
              label="Target Price"
              value={prediction ? `$${prediction.targetPrice.toFixed(2)}` : '—'}
              accent="ai"
            />
            <MetricCard
              label="Risk Score"
              value={prediction ? prediction.riskScore.toFixed(1) : '—'}
              hint={prediction?.riskLabel}
            />
            <MetricCard
              label="Horizon"
              value={prediction ? `${prediction.horizonDays} Days` : '—'}
            />
          </StatGrid>
        </div>

        {/* Right rail — execution + stats + news */}
        <aside className="xl:col-span-4 flex flex-col gap-gutter">
          {/* Execution panel */}
          <Card variant="glass" padded={false} className="p-md sticky top-24">
            <div className="flex gap-1 p-1 bg-surface-container-low rounded-xl mb-md">
              <button
                type="button"
                aria-pressed={side === 'buy'}
                onClick={() => setSide('buy')}
                className={
                  side === 'buy'
                    ? 'flex-1 py-sm rounded-lg bg-price-up text-white font-bold'
                    : 'flex-1 py-sm rounded-lg text-on-surface-variant font-semibold'
                }
              >
                Buy
              </button>
              <button
                type="button"
                aria-pressed={side === 'sell'}
                onClick={() => setSide('sell')}
                className={
                  side === 'sell'
                    ? 'flex-1 py-sm rounded-lg bg-error text-on-error font-bold'
                    : 'flex-1 py-sm rounded-lg text-on-surface-variant font-semibold'
                }
              >
                Sell
              </button>
            </div>
            <FormField label="Amount (Shares)">
              {() => (
                <Input
                  type="number"
                  min={1}
                  value={shares}
                  onChange={(e) => setShares(Math.max(0, Number(e.target.value) || 0))}
                />
              )}
            </FormField>
            <div className="bg-surface-container-low rounded-xl p-sm flex flex-col gap-2 mt-sm">
              <div className="flex justify-between text-body-sm">
                <span className="text-on-surface-variant">Estimated cost</span>
                <span className="font-bold num text-on-surface">
                  ${estimatedCost.toFixed(2)}
                </span>
              </div>
              <div className="flex justify-between text-body-sm">
                <span className="text-on-surface-variant">Per-share</span>
                <span className="font-bold num text-on-surface">${price.toFixed(2)}</span>
              </div>
            </div>
            <Button
              variant={side === 'buy' ? 'success' : 'destructive'}
              fullWidth
              size="lg"
              loading={placeOrder.isPending}
              onClick={() => placeOrder.mutate()}
              leadingIcon="lock"
              className="mt-md"
            >
              Place {side === 'buy' ? 'buy' : 'sell'} order
            </Button>
            <p className="text-label-md text-on-surface-variant text-center mt-2">
              Secure paper trading · simulated execution
            </p>
          </Card>

          {/* Market stats / fundamentals */}
          <Card variant="glass" padded={false} className="p-md">
            <h4 className="text-headline-sm text-on-surface mb-md">Market Stats</h4>
            <div className="flex flex-col gap-sm">
              {[
                ['Market Cap', formatCompact(detail?.marketData?.marketCap)],
                ['P/E Ratio', detail?.marketData?.peRatio?.toFixed(2) ?? '—'],
                ['Volume', formatCompact(detail?.marketData?.volume)],
                ['Open', detail?.currentPrice?.openPrice?.toFixed(2) ?? '—'],
                ['High', detail?.currentPrice?.highPrice?.toFixed(2) ?? '—'],
                ['Low', detail?.currentPrice?.lowPrice?.toFixed(2) ?? '—'],
              ].map(([label, value]) => (
                <div
                  key={label}
                  className="flex justify-between py-2 border-b last:border-b-0 border-outline-variant/40"
                >
                  <span className="text-body-sm text-on-surface-variant">{label}</span>
                  <span className="font-bold num text-on-surface">{value}</span>
                </div>
              ))}
            </div>
          </Card>

          {/* Recommendation summary */}
          {detail?.latestRecommendation ? (
            <Card variant="glass" padded={false} className="p-md">
              <div className="flex items-center justify-between mb-sm">
                <h4 className="text-headline-sm text-on-surface">Latest signal</h4>
                <Badge tone="ai" filled icon="psychology">
                  AI
                </Badge>
              </div>
              <p className="text-body-sm text-on-surface-variant">
                {detail.latestRecommendation.reasoning ?? 'No reasoning recorded.'}
              </p>
            </Card>
          ) : null}

          {/* Latest News */}
          <Card variant="glass" padded={false} className="p-md">
            <div className="flex items-center justify-between mb-sm">
              <h4 className="text-headline-sm text-on-surface">Latest News</h4>
              <IconButton
                icon="refresh"
                label="Refresh news"
                size="sm"
                disabled={refreshNews.isPending}
                onClick={() => refreshNews.mutate()}
              />
            </div>
            {newsLoading ? (
              <Skeleton className="h-32 w-full" />
            ) : news && news.length > 0 ? (
              <ul className="flex flex-col">
                {news.slice(0, 6).map((article) => {
                  const dot =
                    article.sentiment === 'positive'
                      ? 'bg-price-up'
                      : article.sentiment === 'negative'
                        ? 'bg-price-down'
                        : 'bg-on-surface-variant';
                  const when = new Date(article.publishedAt);
                  const diffH = Math.max(0, Math.floor((Date.now() - when.getTime()) / 3_600_000));
                  const relative =
                    diffH < 1
                      ? 'just now'
                      : diffH < 24
                        ? `${diffH}h ago`
                        : `${Math.floor(diffH / 24)}d ago`;
                  return (
                    <li
                      key={article.id}
                      className="py-2 border-b last:border-b-0 border-outline-variant/40"
                    >
                      <a
                        href={article.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="flex items-start gap-2 hover:text-primary"
                      >
                        <span
                          className={`mt-1.5 w-2 h-2 rounded-full flex-shrink-0 ${dot}`}
                          title={article.sentiment}
                        />
                        <div className="flex-1 min-w-0">
                          <p className="text-body-sm text-on-surface font-medium line-clamp-2">
                            {article.title}
                          </p>
                          <p className="text-label-md text-on-surface-variant mt-0.5">
                            {article.source} · {relative}
                          </p>
                        </div>
                      </a>
                    </li>
                  );
                })}
              </ul>
            ) : (
              <EmptyState
                icon="newspaper"
                title="No news yet"
                description="Tap refresh to fetch headlines for this symbol."
              />
            )}
          </Card>
        </aside>
      </div>
    </MainLayout>
  );
}
