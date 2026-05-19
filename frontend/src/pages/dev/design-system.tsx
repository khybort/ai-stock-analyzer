/**
 * Design System Gallery
 *
 * Dev-only route that renders every primitive and composite across both
 * themes and densities. Used as the visual contract / regression baseline
 * for the design-system rollout.
 */
import { useMemo } from 'react';
import Head from 'next/head';
import {
  AIInsightBlock,
  Alert,
  Avatar,
  Badge,
  Button,
  Card,
  CardBody,
  CardHeader,
  CardSubtitle,
  CardTitle,
  ChartFrame,
  ConfidenceBar,
  ConfidenceRing,
  DeltaBadge,
  Dialog,
  DonutAllocation,
  EmptyState,
  FormField,
  GaugeRisk,
  IconButton,
  Input,
  MaterialIcon,
  MetricCard,
  PageHeader,
  Pagination,
  PriceTag,
  RecommendationBadge,
  SectorHeatmap,
  Select,
  SignalCard,
  Skeleton,
  SkeletonCard,
  SkeletonTable,
  SparklineMini,
  Spinner,
  StatGrid,
  Switch,
  Table,
  TBody,
  TD,
  TH,
  THead,
  Tabs,
  Toolbar,
  ToolbarDivider,
  ToolbarField,
  Tooltip,
  TR,
  WidgetShell,
  useDesignSystem,
} from '@/design-system';
import { useState } from 'react';

const SECTION_GAP = 'mt-lg';

function SectionTitle({ id, eyebrow, title }: { id: string; eyebrow: string; title: string }) {
  return (
    <header id={id} className="flex items-end justify-between gap-md mb-md scroll-mt-24">
      <div>
        <span className="text-label-caps text-ai-accent uppercase tracking-widest">{eyebrow}</span>
        <h2 className="text-headline-lg text-on-surface">{title}</h2>
      </div>
      <a href={`#${id}`} className="text-label-md text-on-surface-variant hover:text-primary">
        #{id}
      </a>
    </header>
  );
}

export default function DesignSystemGallery() {
  const { theme, density, brand, setTheme, setDensity, setBrand } = useDesignSystem();
  const [page, setPage] = useState(1);
  const [activeTab, setActiveTab] = useState('1d');
  const [dialogOpen, setDialogOpen] = useState(false);

  const spark = useMemo(
    () =>
      Array.from({ length: 24 }, (_, i) =>
        Math.sin(i * 0.5) * 8 + i * 1.5 + (Math.random() - 0.5) * 2,
      ),
    [],
  );

  return (
    <div className="min-h-screen ds-mesh-bg">
      <Head>
        <title>Design System Gallery</title>
      </Head>

      {/* Control bar */}
      <header className="sticky top-0 z-50 ds-glass border-b border-glass-border px-md py-sm">
        <div className="max-w-container-max mx-auto flex flex-wrap items-center gap-md">
          <strong className="text-headline-sm text-primary">Design System</strong>
          <span className="text-label-md text-on-surface-variant">
            theme · density · brand controls
          </span>
          <div className="ml-auto flex flex-wrap gap-sm items-center">
            <Tabs
              variant="segmented"
              tabs={[
                { id: 'dark', label: 'Dark' },
                { id: 'light', label: 'Light' },
              ]}
              active={theme}
              onChange={(id) => setTheme(id as 'dark' | 'light')}
            />
            <Tabs
              variant="segmented"
              tabs={[
                { id: 'comfortable', label: 'Comfortable' },
                { id: 'compact', label: 'Compact' },
              ]}
              active={density}
              onChange={(id) => setDensity(id as 'comfortable' | 'compact')}
            />
            <Tabs
              variant="segmented"
              tabs={[
                { id: 'default', label: 'Default' },
                { id: 'emerald', label: 'Emerald' },
                { id: 'sunset', label: 'Sunset' },
              ]}
              active={brand}
              onChange={(id) => setBrand(id as 'default' | 'emerald' | 'sunset')}
            />
          </div>
        </div>
      </header>

      <main className="max-w-container-max mx-auto px-md py-lg flex flex-col gap-xl">
        <PageHeader
          eyebrow="Reference"
          title="Design System Gallery"
          subtitle="Every primitive and composite, in every theme + density combination. Used as the visual contract for the platform."
          actions={
            <>
              <Button variant="outline" leadingIcon="article">
                Spec
              </Button>
              <Button variant="primary" leadingIcon="bug_report">
                Report issue
              </Button>
            </>
          }
        />

        {/* Tokens */}
        <section>
          <SectionTitle id="tokens" eyebrow="01" title="Color tokens" />
          <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-sm">
            {[
              'primary',
              'secondary',
              'tertiary',
              'surface',
              'surface-container',
              'surface-container-high',
              'on-surface',
              'on-surface-variant',
              'outline',
              'error',
              'ai-accent',
              'price-up',
              'price-down',
              'price-flat',
              'mesh-indigo',
              'mesh-lavender',
            ].map((tok) => (
              <div key={tok} className="rounded-xl border border-outline-variant/40 overflow-hidden">
                <div
                  className="h-16"
                  style={{ background: `var(--color-${tok})` }}
                  aria-hidden
                />
                <div className="px-sm py-2 text-label-md text-on-surface-variant uppercase">
                  {tok}
                </div>
              </div>
            ))}
          </div>
        </section>

        {/* Buttons */}
        <section>
          <SectionTitle id="buttons" eyebrow="02" title="Buttons" />
          <Card variant="glass" className="flex flex-wrap gap-sm">
            <Button variant="primary">Primary</Button>
            <Button variant="secondary">Secondary</Button>
            <Button variant="ghost">Ghost</Button>
            <Button variant="outline">Outline</Button>
            <Button variant="destructive">Destructive</Button>
            <Button variant="success">Success</Button>
            <Button variant="ai" leadingIcon="psychology">
              AI action
            </Button>
            <Button variant="premium" leadingIcon="workspace_premium">
              Upgrade
            </Button>
            <Button variant="primary" loading>
              Loading
            </Button>
            <Button variant="primary" disabled>
              Disabled
            </Button>
            <IconButton icon="search" label="Search" />
            <IconButton icon="notifications" label="Notifications" variant="tinted" />
          </Card>
        </section>

        {/* Form primitives */}
        <section>
          <SectionTitle id="forms" eyebrow="03" title="Form primitives" />
          <Card variant="glass" className="grid grid-cols-1 md:grid-cols-2 gap-md">
            <FormField label="Email" description="We never share this with anyone.">
              {() => <Input type="email" placeholder="you@example.com" leadingIcon="mail" />}
            </FormField>
            <FormField label="Password" required error="Password is required">
              {({ invalid }) => (
                <Input type="password" invalid={invalid} leadingIcon="lock" placeholder="••••••" />
              )}
            </FormField>
            <FormField label="Sector">
              {() => (
                <Select defaultValue="tech">
                  <option value="tech">Technology</option>
                  <option value="fin">Financials</option>
                </Select>
              )}
            </FormField>
            <div className="flex items-center gap-md">
              <Switch label="Email me daily summaries" defaultChecked />
              <Switch label="Push notifications" />
            </div>
          </Card>
        </section>

        {/* Badges + indicators */}
        <section>
          <SectionTitle id="badges" eyebrow="04" title="Badges, deltas, prices" />
          <Card variant="glass" className="flex flex-wrap gap-md items-center">
            <Badge tone="primary">Primary</Badge>
            <Badge tone="success" icon="trending_up" filled>
              Bullish
            </Badge>
            <Badge tone="danger" icon="trending_down" filled>
              Bearish
            </Badge>
            <Badge tone="ai" icon="auto_awesome" filled>
              AI
            </Badge>
            <RecommendationBadge recommendation="STRONG_BUY" score={98} />
            <RecommendationBadge recommendation="SELL" />
            <RecommendationBadge recommendation="HOLD" />
            <DeltaBadge value={2.34} />
            <DeltaBadge value={-1.05} />
            <DeltaBadge value={0} />
            <PriceTag value={189.42} size="lg" />
            <PriceTag value={189.42} previous={188.01} size="md" showArrow flash />
          </Card>
        </section>

        {/* Tabs + Pagination + Tooltip */}
        <section>
          <SectionTitle id="navigation" eyebrow="05" title="Tabs, pagination, tooltip" />
          <Card variant="glass" className="flex flex-col gap-md">
            <Tabs
              variant="segmented"
              tabs={[
                { id: '1d', label: '1D' },
                { id: '5d', label: '5D' },
                { id: '1m', label: '1M' },
                { id: '1y', label: '1Y' },
              ]}
              active={activeTab}
              onChange={setActiveTab}
            />
            <Tabs
              variant="underline"
              tabs={[
                { id: 'overview', label: 'Overview' },
                { id: 'fundamentals', label: 'Fundamentals' },
                { id: 'sentiment', label: 'Sentiment' },
              ]}
              active="overview"
            />
            <Pagination page={page} totalPages={12} onPageChange={setPage} />
            <Tooltip content="Click for fundamentals">
              <Button variant="ghost" leadingIcon="info">
                Hover me
              </Button>
            </Tooltip>
          </Card>
        </section>

        {/* Cards & alerts */}
        <section>
          <SectionTitle id="cards" eyebrow="06" title="Cards & alerts" />
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-gutter">
            <Card variant="solid">
              <CardHeader>
                <div>
                  <CardTitle>Solid card</CardTitle>
                  <CardSubtitle>Subdued surface</CardSubtitle>
                </div>
                <MaterialIcon name="info" />
              </CardHeader>
              <CardBody>
                <p className="text-body-sm text-on-surface-variant">
                  Default opaque container used for stat blocks and lists.
                </p>
              </CardBody>
            </Card>
            <Card variant="glass" innerGlow>
              <CardHeader>
                <CardTitle>Glass card</CardTitle>
                <Badge tone="ai">AI</Badge>
              </CardHeader>
              <CardBody>
                <p className="text-body-sm text-on-surface-variant">
                  Frosted surface used for primary hero blocks and bento cells.
                </p>
              </CardBody>
            </Card>
            <Alert tone="ai" title="Insight ready">
              The Precision Core engine surfaced a new sentiment shift in tech.
            </Alert>
          </div>
        </section>

        {/* Metric cards */}
        <section>
          <SectionTitle id="metrics" eyebrow="07" title="MetricCards & SparklineMini" />
          <StatGrid columns={4}>
            <MetricCard
              label="S&P 500"
              value="5,241.53"
              deltaPct={1.24}
              accent="success"
              sparkline={spark}
            />
            <MetricCard
              label="NASDAQ 100"
              value="18,352.10"
              deltaPct={2.15}
              accent="success"
              sparkline={spark.map((x) => x * 1.2)}
            />
            <MetricCard
              label="DOW Jones"
              value="39,475.90"
              deltaPct={-0.12}
              accent="danger"
              sparkline={spark.map((x) => -x)}
            />
            <MetricCard
              label="AI Confidence"
              value="94.2%"
              hint="Precision Core"
              accent="ai"
              icon={<MaterialIcon name="psychology" className="text-ai-accent" filled />}
            />
          </StatGrid>
          <div className="mt-md grid grid-cols-2 md:grid-cols-4 gap-sm items-center">
            <SparklineMini data={spark} />
            <SparklineMini data={spark.map((x) => -x)} direction="down" />
            <SparklineMini data={spark.map((x) => x * 0.1)} direction="flat" />
            <SparklineMini data={spark.map((_, i) => i)} />
          </div>
        </section>

        {/* AI Insight & confidence */}
        <section>
          <SectionTitle id="ai" eyebrow="08" title="AI insight & confidence" />
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-gutter">
            <AIInsightBlock
              className="lg:col-span-2"
              title="Bullish divergence in semiconductors"
              body="Sentiment analysis across 24,000 news nodes shows institutional accumulation in NVDA, AMD, and TSMC over the past 72 hours. Combined with positive RSI divergence on 4h charts, our engine flags this as a high-conviction setup."
              outlook="bullish"
              confidencePct={94.2}
              horizonDays={14}
              modelVersion="Alpha Engine v4.2"
              actions={
                <>
                  <Button variant="ai" size="sm">
                    Execute plan
                  </Button>
                  <Button variant="ghost" size="sm">
                    Dismiss
                  </Button>
                </>
              }
            />
            <Card variant="glass" className="flex flex-col items-center justify-center gap-md">
              <ConfidenceRing value={94} size="lg" />
              <ConfidenceBar value={68} />
              <ConfidenceBar value={32} />
            </Card>
          </div>
        </section>

        {/* Signals + Heatmap */}
        <section>
          <SectionTitle id="signals" eyebrow="09" title="SignalCards & SectorHeatmap" />
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-gutter">
            <Card variant="glass" className="flex flex-col gap-sm">
              <SignalCard
                type="buy"
                symbol="NVDA"
                title="Price breakout confirmed"
                target="$910.00"
                score="98.2"
                timestamp="2m ago"
              />
              <SignalCard
                type="risk-alert"
                symbol="TSLA"
                title="Increased bearish momentum"
                support="$170.00"
                timestamp="14m ago"
              />
              <SignalCard
                type="sentiment-shift"
                symbol="AAPL"
                title="Positive social volume spike"
                score="0.78"
                timestamp="1h ago"
              />
            </Card>
            <Card variant="glass">
              <SectorHeatmap
                cells={[
                  { label: 'Tech', changePct: 2.4, span: 2 },
                  { label: 'Health', changePct: 0.8 },
                  { label: 'Energy', changePct: -0.5 },
                  { label: 'Finance', changePct: 0.0 },
                  { label: 'Cyclical', changePct: 1.2 },
                  { label: 'Defensive', changePct: -0.2 },
                ]}
              />
            </Card>
          </div>
        </section>

        {/* Donut + Gauge */}
        <section>
          <SectionTitle id="charts" eyebrow="10" title="DonutAllocation & GaugeRisk" />
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-gutter">
            <Card variant="glass">
              <DonutAllocation
                segments={[
                  { label: 'Equities', value: 45, color: 'primary' },
                  { label: 'Crypto', value: 25, color: 'ai-accent' },
                  { label: 'Fixed income', value: 20, color: 'secondary' },
                  { label: 'Commodities', value: 10, color: 'tertiary' },
                ]}
                centerLabel="Total"
                centerValue="$1.42M"
                centerSub="+12.4%"
              />
            </Card>
            <Card variant="glass" className="flex items-center justify-center">
              <GaugeRisk value={74} />
            </Card>
          </div>
        </section>

        {/* Chart frame */}
        <section>
          <SectionTitle id="chartframe" eyebrow="11" title="ChartFrame" />
          <ChartFrame
            title="Equity curve"
            activeRange={activeTab}
            onRangeChange={setActiveTab}
            height={280}
            empty
            emptyMessage="No data plugged into the gallery preview."
          />
        </section>

        {/* WidgetShell */}
        <section>
          <SectionTitle id="widget" eyebrow="12" title="WidgetShell" />
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-gutter">
            <WidgetShell
              title="Recent recommendations"
              subtitle="Top picks for this week"
              lastUpdated="2m ago"
              onRefresh={() => undefined}
              onConfigure={() => undefined}
              onRemove={() => undefined}
              draggable
            >
              <ul className="flex flex-col gap-2">
                <li className="flex justify-between text-body-sm">
                  <span>NVDA — Strong Buy</span>
                  <span className="text-price-up num">+4.12%</span>
                </li>
                <li className="flex justify-between text-body-sm">
                  <span>MSFT — Buy</span>
                  <span className="text-price-up num">+1.05%</span>
                </li>
                <li className="flex justify-between text-body-sm">
                  <span>TSLA — Hold</span>
                  <span className="text-price-down num">-2.34%</span>
                </li>
              </ul>
            </WidgetShell>
            <WidgetShell title="Portfolio summary" subtitle="Day P/L" lastUpdated="just now">
              <p className="text-data-lg num">$+1,420.42</p>
            </WidgetShell>
          </div>
        </section>

        {/* Tables + Toolbar */}
        <section>
          <SectionTitle id="tables" eyebrow="13" title="Tables, toolbars" />
          <Toolbar className="mb-md">
            <ToolbarField label="Sector">
              <Select defaultValue="tech">
                <option value="tech">Technology</option>
                <option value="health">Healthcare</option>
              </Select>
            </ToolbarField>
            <ToolbarField label="Sentiment">
              <Select defaultValue="bull">
                <option value="bull">Bullish</option>
                <option value="bear">Bearish</option>
              </Select>
            </ToolbarField>
            <ToolbarDivider />
            <Button variant="ghost" leadingIcon="filter_list">
              More filters
            </Button>
            <Button variant="primary" leadingIcon="save">
              Save view
            </Button>
          </Toolbar>
          <Card variant="glass" padded={false} className="overflow-hidden">
            <Table>
              <THead>
                <TR>
                  <TH>Symbol</TH>
                  <TH className="text-right">Price</TH>
                  <TH className="text-right">Change</TH>
                  <TH>Recommendation</TH>
                  <TH className="text-center">Score</TH>
                </TR>
              </THead>
              <TBody>
                {[
                  { sym: 'NVDA', price: 892.4, change: 3.42, rec: 'STRONG_BUY' as const, score: 92 },
                  { sym: 'TSLA', price: 172.63, change: -1.15, rec: 'SELL' as const, score: 45 },
                  { sym: 'AMZN', price: 180.12, change: 0.88, rec: 'BUY' as const, score: 78 },
                ].map((row) => (
                  <TR key={row.sym}>
                    <TD className="font-semibold">{row.sym}</TD>
                    <TD className="text-right">
                      <PriceTag value={row.price} />
                    </TD>
                    <TD className="text-right">
                      <DeltaBadge value={row.change} />
                    </TD>
                    <TD>
                      <RecommendationBadge recommendation={row.rec} score={row.score} />
                    </TD>
                    <TD className="text-center">
                      <ConfidenceRing value={row.score} size="sm" />
                    </TD>
                  </TR>
                ))}
              </TBody>
            </Table>
          </Card>
        </section>

        {/* States */}
        <section>
          <SectionTitle id="states" eyebrow="14" title="Loading, empty, modal" />
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-gutter">
            <SkeletonCard />
            <Card variant="glass" padded={false} className="p-md">
              <SkeletonTable rows={4} cols={3} />
            </Card>
            <EmptyState
              icon="bookmark_added"
              title="No watchlist yet"
              description="Add stocks to your watchlist to see them appear here."
              action={
                <Button variant="primary" size="sm">
                  Browse stocks
                </Button>
              }
            />
          </div>
          <div className="mt-md flex items-center gap-md">
            <Spinner size="sm" />
            <Spinner size="md" />
            <Spinner size="lg" />
            <Skeleton className="h-6 w-32" />
            <Button onClick={() => setDialogOpen(true)}>Open dialog</Button>
            <Dialog
              open={dialogOpen}
              onClose={() => setDialogOpen(false)}
              title="Demo dialog"
              description="Dialogs use the same glass treatment as cards."
              footer={
                <>
                  <Button variant="ghost" onClick={() => setDialogOpen(false)}>
                    Cancel
                  </Button>
                  <Button variant="primary" onClick={() => setDialogOpen(false)}>
                    Confirm
                  </Button>
                </>
              }
            >
              <p className="text-body-sm text-on-surface-variant">
                Dialog body content goes here.
              </p>
            </Dialog>
          </div>
        </section>

        {/* Avatars */}
        <section>
          <SectionTitle id="avatars" eyebrow="15" title="Avatars" />
          <Card variant="glass" className="flex items-center gap-md">
            <Avatar name="Alex Sterling" size="sm" />
            <Avatar name="Alex Sterling" size="md" ring />
            <Avatar name="Alex Sterling" size="lg" />
          </Card>
        </section>
      </main>
    </div>
  );
}
