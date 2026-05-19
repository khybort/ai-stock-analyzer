/**
 * Stocks Screener — Compact-density mockup.
 *
 * Header + filter toolbar + dense DataTable + pagination + AI insights bento.
 */
import { useMemo, useState } from 'react';
import { useRouter } from 'next/router';
import { useQuery } from '@tanstack/react-query';
import MainLayout from '@/presentation/layouts/MainLayout';
import { useAuth } from '@/presentation/hooks/useAuth';
import { ApiClient } from '@/infrastructure/clients/ApiClient';
import { AuthService } from '@/infrastructure/services/AuthService';
import { StockRepository } from '@/infrastructure/repositories/StockRepository';
import { useDebounce } from '@/presentation/hooks/useDebounce';
import { useDesignSystem } from '@/design-system/providers/ThemeProvider';
import {
  Badge,
  Button,
  Card,
  ConfidenceRing,
  DeltaBadge,
  EmptyState,
  Input,
  MaterialIcon,
  Pagination,
  PriceTag,
  Select,
  Skeleton,
  Table,
  TBody,
  TD,
  TH,
  THead,
  Toolbar,
  ToolbarDivider,
  ToolbarField,
  TR,
  StatGrid,
  MetricCard,
  PageHeader,
} from '@/design-system';

const authService = new AuthService();
const apiClient = new ApiClient(
  process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000',
  authService,
);
const stockRepository = new StockRepository(apiClient);

const SECTORS = ['All sectors', 'Technology', 'Financials', 'Healthcare', 'Energy', 'Consumer'];
const CAPS = ['All caps', 'Mega-Cap ($200B+)', 'Large-Cap', 'Mid-Cap', 'Small-Cap'];
const SENTIMENTS = ['Any sentiment', 'Strong Bull', 'Bullish', 'Neutral', 'Bearish'];

interface ScreenerRow {
  symbol: string;
  name: string;
  sector?: string;
  price?: number;
  changePct?: number;
  marketCap?: number;
  peRatio?: number;
  sentiment?: 'Strong Bull' | 'Bullish' | 'Neutral' | 'Bearish';
  score?: number;
}

function formatCompact(value?: number): string {
  if (value == null || !Number.isFinite(value)) return '—';
  if (Math.abs(value) >= 1e12) return `${(value / 1e12).toFixed(2)}T`;
  if (Math.abs(value) >= 1e9) return `${(value / 1e9).toFixed(2)}B`;
  if (Math.abs(value) >= 1e6) return `${(value / 1e6).toFixed(2)}M`;
  return new Intl.NumberFormat('en-US', { maximumFractionDigits: 2 }).format(value);
}

export default function StocksPage() {
  useAuth('/login');
  const router = useRouter();
  const { setDensity } = useDesignSystem();
  const [query, setQuery] = useState('');
  const debounced = useDebounce(query, 300);
  const [page, setPage] = useState(1);
  const [sector, setSector] = useState(SECTORS[0]);
  const [cap, setCap] = useState(CAPS[0]);
  const [sentiment, setSentiment] = useState(SENTIMENTS[0]);

  const { data: rows, isLoading } = useQuery<ScreenerRow[]>({
    queryKey: ['screener', debounced, sector, cap, sentiment, page],
    queryFn: async () => {
      if (debounced) {
        const results = await stockRepository.search(debounced, 25);
        return results.map((s) => ({ symbol: s.symbol, name: s.name, sector: s.sector }));
      }
      try {
        const res = await apiClient.instance.get('/market-screener/discover', {
          params: { limit: 20, sector: sector === 'All sectors' ? undefined : sector.toLowerCase() },
        });
        const list = (res.data?.stocks ?? res.data?.results ?? []) as Array<Record<string, unknown>>;
        return list.map((r) => ({
          symbol: String(r.symbol ?? ''),
          name: String(r.name ?? r.symbol ?? ''),
          sector: r.sector ? String(r.sector) : undefined,
          price: r.price != null ? Number(r.price) : undefined,
          changePct: r.change_percent != null ? Number(r.change_percent) : undefined,
          marketCap: r.market_cap != null ? Number(r.market_cap) : undefined,
          peRatio: r.pe_ratio != null ? Number(r.pe_ratio) : undefined,
          sentiment: r.sentiment as ScreenerRow['sentiment'],
          score: r.score != null ? Number(r.score) : undefined,
        }));
      } catch {
        return [];
      }
    },
  });

  const visible = rows ?? [];
  const totalPages = Math.max(1, Math.ceil(visible.length / 10));

  const insights = useMemo(() => {
    if (visible.length === 0) return null;
    const sorted = [...visible].sort((a, b) => (b.changePct ?? 0) - (a.changePct ?? 0));
    return {
      topMover: sorted[0],
      bottomMover: sorted[sorted.length - 1],
    };
  }, [visible]);

  return (
    <MainLayout>
      <PageHeader
        eyebrow="Smart Engine Overview"
        title="Equity Screener"
        subtitle="Analyze 15,000+ global assets using real-time institutional data and predictive AI sentiment modeling."
        actions={
          <>
            <Button variant="outline" leadingIcon="save">
              Save view
            </Button>
            <Button
              variant="ghost"
              onClick={() => setDensity('compact')}
              leadingIcon="density_small"
            >
              Compact density
            </Button>
            <Button variant="primary" leadingIcon="add">
              Create alert
            </Button>
          </>
        }
      />

      {/* Filters */}
      <Toolbar className="mt-md">
        <ToolbarField label="Search">
          <Input
            leadingIcon="search"
            placeholder="Filter by symbol or name"
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              setPage(1);
            }}
          />
        </ToolbarField>
        <ToolbarField label="Sector">
          <Select value={sector} onChange={(e) => setSector(e.target.value)}>
            {SECTORS.map((s) => (
              <option key={s}>{s}</option>
            ))}
          </Select>
        </ToolbarField>
        <ToolbarField label="Market cap">
          <Select value={cap} onChange={(e) => setCap(e.target.value)}>
            {CAPS.map((c) => (
              <option key={c}>{c}</option>
            ))}
          </Select>
        </ToolbarField>
        <ToolbarField label="AI sentiment">
          <Select value={sentiment} onChange={(e) => setSentiment(e.target.value)}>
            {SENTIMENTS.map((s) => (
              <option key={s}>{s}</option>
            ))}
          </Select>
        </ToolbarField>
        <ToolbarDivider />
        <div className="flex items-center gap-sm ml-auto">
          <Button variant="secondary" leadingIcon="tune">
            Advanced
          </Button>
          <Button
            variant="ghost"
            onClick={() => {
              setQuery('');
              setSector(SECTORS[0]);
              setCap(CAPS[0]);
              setSentiment(SENTIMENTS[0]);
              setPage(1);
            }}
          >
            Clear all
          </Button>
        </div>
      </Toolbar>

      {/* Table */}
      <Card variant="glass" padded={false} className="mt-md p-0 overflow-hidden">
        {isLoading ? (
          <div className="p-md">
            <Skeleton className="h-9 w-full mb-2" />
            <Skeleton className="h-9 w-full mb-2" />
            <Skeleton className="h-9 w-full mb-2" />
            <Skeleton className="h-9 w-full" />
          </div>
        ) : visible.length > 0 ? (
          <Table>
            <THead>
              <TR>
                <TH>Ticker</TH>
                <TH className="text-right">Price</TH>
                <TH className="text-right">24h Change</TH>
                <TH className="text-right">Market Cap</TH>
                <TH className="text-right">P/E</TH>
                <TH>AI Sentiment</TH>
                <TH className="text-center">Score</TH>
                <TH className="text-right" />
              </TR>
            </THead>
            <TBody>
              {visible.slice((page - 1) * 10, page * 10).map((row) => (
                <TR
                  key={row.symbol}
                  className="cursor-pointer"
                  onClick={() => router.push(`/stocks/${row.symbol}`)}
                >
                  <TD>
                    <div className="flex items-center gap-2">
                      <div className="w-8 h-8 rounded-lg bg-surface-container-high text-primary font-bold flex items-center justify-center text-[11px]">
                        {row.symbol.slice(0, 4)}
                      </div>
                      <div>
                        <div className="text-on-surface font-semibold num">{row.symbol}</div>
                        <div className="text-label-md text-on-surface-variant">
                          {row.sector ?? row.name}
                        </div>
                      </div>
                    </div>
                  </TD>
                  <TD className="text-right">
                    {row.price != null ? <PriceTag value={row.price} /> : '—'}
                  </TD>
                  <TD className="text-right">
                    {row.changePct != null ? <DeltaBadge value={row.changePct} /> : '—'}
                  </TD>
                  <TD className="text-right num text-on-surface-variant">
                    {formatCompact(row.marketCap)}
                  </TD>
                  <TD className="text-right num text-on-surface-variant">
                    {row.peRatio ? row.peRatio.toFixed(1) : '—'}
                  </TD>
                  <TD>
                    {row.sentiment ? (
                      <Badge
                        tone={
                          row.sentiment.includes('Bull')
                            ? 'success'
                            : row.sentiment === 'Bearish'
                              ? 'danger'
                              : 'neutral'
                        }
                        icon={
                          row.sentiment.includes('Bull')
                            ? 'trending_up'
                            : row.sentiment === 'Bearish'
                              ? 'trending_down'
                              : 'horizontal_rule'
                        }
                      >
                        {row.sentiment}
                      </Badge>
                    ) : (
                      <span className="text-on-surface-variant">—</span>
                    )}
                  </TD>
                  <TD className="text-center">
                    {row.score != null ? <ConfidenceRing value={row.score} size="sm" /> : '—'}
                  </TD>
                  <TD className="text-right">
                    <MaterialIcon name="chevron_right" className="text-on-surface-variant" />
                  </TD>
                </TR>
              ))}
            </TBody>
          </Table>
        ) : (
          <div className="p-md">
            <EmptyState
              icon="search_off"
              title="No results"
              description="Adjust your filters or search query to discover matching equities."
            />
          </div>
        )}
        {visible.length > 0 ? (
          <div className="px-md py-3 flex justify-between items-center border-t border-glass-border">
            <span className="text-label-md text-on-surface-variant">
              Showing {(page - 1) * 10 + 1}–{Math.min(page * 10, visible.length)} of{' '}
              {visible.length}
            </span>
            <Pagination page={page} totalPages={totalPages} onPageChange={setPage} />
          </div>
        ) : null}
      </Card>

      {/* AI insights bento */}
      {insights ? (
        <StatGrid columns={3} className="mt-md">
          <MetricCard
            label="Top Momentum"
            value={`${insights.topMover.symbol}`}
            deltaPct={insights.topMover.changePct ?? 0}
            hint={insights.topMover.name}
            accent="success"
          />
          <MetricCard
            label="Bottom Mover"
            value={`${insights.bottomMover.symbol}`}
            deltaPct={insights.bottomMover.changePct ?? 0}
            hint={insights.bottomMover.name}
            accent="danger"
          />
          <MetricCard
            label="Precision Engine"
            value="DCA Phase"
            hint="5% allocation increase suggested in semi-conductors"
            accent="ai"
          />
        </StatGrid>
      ) : null}
    </MainLayout>
  );
}
