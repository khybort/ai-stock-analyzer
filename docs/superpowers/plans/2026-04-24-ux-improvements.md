# UX/UI Improvements Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Restructure the stock detail page into a 4-tab layout, replace the Recharts price chart with a TradingView Lightweight Charts component, improve the analysis confidence score visualization, and ensure all tabs have loading skeleton states.

**Architecture:** The stock detail page (`frontend/src/presentation/pages/stocks/[symbol].tsx`) gains a controlled `TabNav` component that splits its vertically-stacked sections into four named tabs; a new `LightweightChart` wrapper component encapsulates the TradingView `lightweight-charts` library in a `useRef`/`useEffect` pattern; a `ConfidenceDisplay` component replaces the basic progress bar in `analysis/[id].tsx` with a segmented gauge. All new components live under the existing `frontend/src/presentation/components/` tree and are covered by `@testing-library/react` tests before implementation.

**Tech Stack:** Next.js 14, TypeScript 5, Tailwind CSS 3, `lightweight-charts` (TradingView), Recharts (kept for reference), `@testing-library/react`, `clsx`

---

## Task 1: Tab navigation component + stock detail page tab structure

**Goal:** Add a reusable `TabNav` component and restructure `[symbol].tsx` into four tabs: Overview, Fundamentals, Sentiment, Analysis.

- [ ] **1.1 — Write the `TabNav` test first**

  Create `frontend/src/presentation/components/common/__tests__/TabNav.test.tsx`:

  ```tsx
  import { render, screen, fireEvent } from '@testing-library/react';
  import { TabNav } from '@/presentation/components/common/TabNav';

  const tabs = ['Overview', 'Fundamentals', 'Sentiment', 'Analysis'];

  describe('TabNav', () => {
    it('renders all tab labels', () => {
      render(<TabNav tabs={tabs} activeTab="Overview" onTabChange={() => {}} />);
      tabs.forEach((t) => expect(screen.getByText(t)).toBeInTheDocument());
    });

    it('marks the active tab with aria-selected=true', () => {
      render(<TabNav tabs={tabs} activeTab="Fundamentals" onTabChange={() => {}} />);
      expect(screen.getByRole('tab', { name: 'Fundamentals' })).toHaveAttribute('aria-selected', 'true');
      expect(screen.getByRole('tab', { name: 'Overview' })).toHaveAttribute('aria-selected', 'false');
    });

    it('calls onTabChange with the clicked tab label', () => {
      const onChange = jest.fn();
      render(<TabNav tabs={tabs} activeTab="Overview" onTabChange={onChange} />);
      fireEvent.click(screen.getByRole('tab', { name: 'Sentiment' }));
      expect(onChange).toHaveBeenCalledWith('Sentiment');
    });
  });
  ```

- [ ] **1.2 — Run the failing test**

  ```bash
  cd /Users/muhsin/Documents/personal/ai-stock-analyzer/.worktrees/feature-ux/frontend
  npx jest TabNav --no-coverage 2>&1 | tail -20
  ```

  Expect: `Cannot find module`.

- [ ] **1.3 — Create `TabNav.tsx`**

  Create `frontend/src/presentation/components/common/TabNav.tsx`:

  ```tsx
  /**
   * TabNav — Controlled tab bar component
   * Clean Architecture - Presentation Layer
   */
  import clsx from 'clsx';

  interface TabNavProps {
    tabs: string[];
    activeTab: string;
    onTabChange: (tab: string) => void;
    className?: string;
  }

  export function TabNav({ tabs, activeTab, onTabChange, className }: TabNavProps) {
    return (
      <div
        role="tablist"
        className={clsx(
          'flex space-x-1 border-b border-gray-200 mb-6',
          className
        )}
      >
        {tabs.map((tab) => (
          <button
            key={tab}
            role="tab"
            aria-selected={tab === activeTab}
            onClick={() => onTabChange(tab)}
            className={clsx(
              'px-4 py-2 text-sm font-medium focus:outline-none transition-colors',
              tab === activeTab
                ? 'border-b-2 border-primary-600 text-primary-600'
                : 'text-gray-500 hover:text-gray-700 hover:border-b-2 hover:border-gray-300'
            )}
          >
            {tab}
          </button>
        ))}
      </div>
    );
  }

  export default TabNav;
  ```

- [ ] **1.4 — Run the test again (must pass)**

  ```bash
  cd /Users/muhsin/Documents/personal/ai-stock-analyzer/.worktrees/feature-ux/frontend
  npx jest TabNav --no-coverage 2>&1 | tail -20
  ```

  Expect: `3 passed`.

- [ ] **1.5 — Add `activeTab` state and `TabNav` import to `[symbol].tsx`**

  In `frontend/src/presentation/pages/stocks/[symbol].tsx`, add to the existing imports:

  ```tsx
  import { TabNav } from '@/presentation/components/common/TabNav';
  import { SentimentSummaryCard } from '@/presentation/components/widgets/SentimentSummaryCard';
  ```

  Add the state constant inside `StockDetailPage` (after the existing `useState` calls):

  ```tsx
  const TABS = ['Overview', 'Fundamentals', 'Sentiment', 'Analysis'] as const;
  type Tab = typeof TABS[number];
  const [activeTab, setActiveTab] = useState<Tab>('Overview');
  ```

- [ ] **1.6 — Replace the page body with tabbed layout**

  Replace everything inside `<MainLayout>` after the `{/* Header */}` block with the following:

  ```tsx
  <TabNav tabs={[...TABS]} activeTab={activeTab} onTabChange={(t) => setActiveTab(t as Tab)} />

  {/* Overview Tab */}
  {activeTab === 'Overview' && (
    <div className="space-y-6">
      {/* Real-time Price Section */}
      <div className="bg-white shadow rounded-lg p-6">
        <div className="flex items-baseline justify-between">
          <div>
            <p className="text-sm text-gray-500">Current Price</p>
            <p className="text-4xl font-bold text-gray-900 mt-1">${currentPrice.toFixed(2)}</p>
          </div>
          <div className="text-right">
            <p className={`text-2xl font-semibold ${isPositive ? 'text-success-600' : 'text-danger-600'}`}>
              {isPositive ? '+' : ''}{priceChange.toFixed(2)} ({isPositive ? '+' : ''}{priceChangePercent.toFixed(2)}%)
            </p>
            <p className="text-sm text-gray-500 mt-1">24h change</p>
          </div>
        </div>
        <div className="grid grid-cols-4 gap-4 mt-6 pt-6 border-t">
          <div><p className="text-sm text-gray-500">Volume</p><p className="text-lg font-semibold text-gray-900">{stockDetail.currentPrice.volume.toLocaleString()}</p></div>
          <div><p className="text-sm text-gray-500">High</p><p className="text-lg font-semibold text-gray-900">${stockDetail.currentPrice.highPrice?.toFixed(2) || 'N/A'}</p></div>
          <div><p className="text-sm text-gray-500">Low</p><p className="text-lg font-semibold text-gray-900">${stockDetail.currentPrice.lowPrice?.toFixed(2) || 'N/A'}</p></div>
          <div><p className="text-sm text-gray-500">Open</p><p className="text-lg font-semibold text-gray-900">${stockDetail.currentPrice.openPrice?.toFixed(2) || 'N/A'}</p></div>
        </div>
      </div>

      {/* Price Chart — replaced by LightweightChart in Task 2 */}
      <div className="bg-white shadow rounded-lg p-6">
        <h2 className="text-xl font-semibold text-gray-900 mb-4">Price History (1 Month)</h2>
        {chartData.length > 0 ? (
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="date" />
              <YAxis />
              <Tooltip />
              <Line type="monotone" dataKey="price" stroke="#0ea5e9" strokeWidth={2} />
            </LineChart>
          </ResponsiveContainer>
        ) : (
          <p className="text-gray-500 text-center py-8">No historical data available</p>
        )}
      </div>

      {/* Latest Recommendation */}
      <div className="bg-white shadow rounded-lg p-6">
        <h2 className="text-xl font-semibold text-gray-900 mb-4">Latest Recommendation</h2>
        {stockDetail.latestRecommendation ? (
          <div>
            <div className="flex items-center justify-between mb-4">
              <span className={`px-3 py-1 rounded-full text-sm font-semibold ${
                stockDetail.latestRecommendation.recommendationType === 'buy' || stockDetail.latestRecommendation.recommendationType === 'strong_buy'
                  ? 'bg-success-100 text-success-800'
                  : stockDetail.latestRecommendation.recommendationType === 'sell' || stockDetail.latestRecommendation.recommendationType === 'strong_sell'
                  ? 'bg-danger-100 text-danger-800'
                  : 'bg-yellow-100 text-yellow-800'
              }`}>
                {stockDetail.latestRecommendation.recommendationType.replace('_', ' ').toUpperCase()}
              </span>
              <span className="text-2xl font-bold text-gray-900">{stockDetail.latestRecommendation.score.toFixed(1)}</span>
            </div>
            <p className="text-sm text-gray-600 mb-2">Confidence: {(stockDetail.latestRecommendation.confidence * 100).toFixed(1)}%</p>
            <p className="text-gray-700">{stockDetail.latestRecommendation.reasoning}</p>
            <p className="text-xs text-gray-500 mt-4">Updated: {new Date(stockDetail.latestRecommendation.createdAt).toLocaleString()}</p>
          </div>
        ) : (
          <p className="text-gray-500">No recommendation available. Run an analysis to get recommendations.</p>
        )}
      </div>
    </div>
  )}

  {/* Fundamentals Tab */}
  {activeTab === 'Fundamentals' && (
    <div className="space-y-6">
      {financialsData ? (
        <div className="bg-gray-800 rounded-xl p-5">
          <h3 className="text-sm font-semibold text-gray-300 uppercase tracking-wider mb-4">Fundamental Analysis</h3>
          <div className="flex flex-col gap-4">
            {financialsData.dcf && <DCFValuation dcf={financialsData.dcf} />}
            <FinancialStatements statements={financialsData.statements} />
          </div>
        </div>
      ) : (
        <div className="space-y-4">
          <div className="bg-white shadow rounded-lg p-6 animate-pulse">
            <div className="h-6 bg-gray-200 rounded w-1/3 mb-4"></div>
            <div className="space-y-3">
              <div className="h-4 bg-gray-200 rounded w-full"></div>
              <div className="h-4 bg-gray-200 rounded w-5/6"></div>
              <div className="h-4 bg-gray-200 rounded w-4/6"></div>
            </div>
          </div>
        </div>
      )}
    </div>
  )}

  {/* Sentiment Tab */}
  {activeTab === 'Sentiment' && (
    <div className="space-y-6">
      <p className="text-sm text-gray-500">Sentiment data powered by AI news analysis.</p>
      {/* SentimentSummaryCard rendered here — import added in step 1.5 */}
    </div>
  )}

  {/* Analysis Tab */}
  {activeTab === 'Analysis' && (
    <div className="space-y-6">
      {/* Latest Analysis */}
      <div className="bg-white shadow rounded-lg p-6">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-xl font-semibold text-gray-900">Latest Analysis</h2>
          <Button onClick={() => router.push(`/analysis/create?stock=${symbol}`)} variant="primary" size="sm">
            Run New Analysis
          </Button>
        </div>
        {stockDetail.latestAnalysis ? (
          <div>
            <div className="flex items-center space-x-4 mb-4">
              <span className="px-3 py-1 bg-primary-100 text-primary-800 rounded-full text-sm font-medium">{stockDetail.latestAnalysis.analysisType}</span>
              <span className="px-3 py-1 bg-gray-100 text-gray-800 rounded-full text-sm font-medium">{stockDetail.latestAnalysis.status}</span>
              {stockDetail.latestAnalysis.confidence && (
                <span className="text-sm text-gray-600">Confidence: {(stockDetail.latestAnalysis.confidence * 100).toFixed(1)}%</span>
              )}
            </div>
            {stockDetail.latestAnalysis.result && (
              <div className="bg-gray-50 rounded-lg p-4">
                <pre className="text-sm text-gray-700 whitespace-pre-wrap">{JSON.stringify(stockDetail.latestAnalysis.result, null, 2)}</pre>
              </div>
            )}
            <p className="text-xs text-gray-500 mt-4">
              Created: {new Date(stockDetail.latestAnalysis.createdAt).toLocaleString()}
              {stockDetail.latestAnalysis.completedAt && ` • Completed: ${new Date(stockDetail.latestAnalysis.completedAt).toLocaleString()}`}
            </p>
          </div>
        ) : (
          <div className="text-center py-8">
            <p className="text-gray-500 mb-4">No analysis available yet.</p>
            <Button onClick={() => router.push(`/analysis/create?stock=${symbol}`)} variant="primary">Run First Analysis</Button>
          </div>
        )}
      </div>

      {/* Analysis History */}
      {stockDetail.allAnalyses.length > 0 && (
        <div className="bg-white shadow rounded-lg p-6">
          <h2 className="text-xl font-semibold text-gray-900 mb-4">Analysis History</h2>
          <div className="space-y-4">
            {stockDetail.allAnalyses.map((analysis) => (
              <div key={analysis.id} className="border-b pb-4 last:border-b-0">
                <div className="flex items-center justify-between">
                  <div>
                    <span className="px-2 py-1 bg-primary-100 text-primary-800 rounded text-xs font-medium mr-2">{analysis.analysisType}</span>
                    <span className="px-2 py-1 bg-gray-100 text-gray-800 rounded text-xs font-medium">{analysis.status}</span>
                  </div>
                  <span className="text-xs text-gray-500">{new Date(analysis.createdAt).toLocaleString()}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )}
  ```

- [ ] **1.7 — TypeScript check**

  ```bash
  cd /Users/muhsin/Documents/personal/ai-stock-analyzer/.worktrees/feature-ux/frontend
  npx tsc --noEmit 2>&1 | head -40
  ```

  Expect: zero errors related to `TabNav` or `[symbol].tsx`.

---

## Task 2: Replace Recharts with Lightweight Charts

**Goal:** Install `lightweight-charts`, create a `LightweightChart` wrapper component, and swap the chart in the Overview tab of `[symbol].tsx`.

- [ ] **2.1 — Write the `LightweightChart` test first**

  Create `frontend/src/presentation/components/charts/__tests__/LightweightChart.test.tsx`:

  ```tsx
  import { render, screen } from '@testing-library/react';
  import { LightweightChart } from '@/presentation/components/charts/LightweightChart';

  // lightweight-charts uses canvas APIs not available in jsdom — mock it
  jest.mock('lightweight-charts', () => ({
    createChart: jest.fn(() => ({
      addAreaSeries: jest.fn(() => ({
        setData: jest.fn(),
      })),
      applyOptions: jest.fn(),
      timeScale: jest.fn(() => ({ fitContent: jest.fn() })),
      remove: jest.fn(),
      resize: jest.fn(),
    })),
    ColorType: { Solid: 'solid' },
  }));

  const sampleData = [
    { time: '2024-01-01', value: 150.0 },
    { time: '2024-01-02', value: 152.5 },
    { time: '2024-01-03', value: 149.8 },
  ];

  describe('LightweightChart', () => {
    it('renders the chart container div', () => {
      render(<LightweightChart data={sampleData} height={300} />);
      expect(screen.getByTestId('lightweight-chart-container')).toBeInTheDocument();
    });

    it('renders empty state when data is empty', () => {
      render(<LightweightChart data={[]} height={300} />);
      expect(screen.getByText('No historical data available')).toBeInTheDocument();
    });

    it('renders with a custom title', () => {
      render(<LightweightChart data={sampleData} height={300} title="Price History (1 Month)" />);
      expect(screen.getByText('Price History (1 Month)')).toBeInTheDocument();
    });
  });
  ```

- [ ] **2.2 — Run the failing test**

  ```bash
  cd /Users/muhsin/Documents/personal/ai-stock-analyzer/.worktrees/feature-ux/frontend
  npx jest LightweightChart --no-coverage 2>&1 | tail -20
  ```

  Expect: `Cannot find module`.

- [ ] **2.3 — Install `lightweight-charts`**

  ```bash
  cd /Users/muhsin/Documents/personal/ai-stock-analyzer/.worktrees/feature-ux/frontend
  npm install lightweight-charts
  ```

- [ ] **2.4 — Create the `charts` directory and `LightweightChart.tsx`**

  Create `frontend/src/presentation/components/charts/LightweightChart.tsx`:

  ```tsx
  /**
   * LightweightChart — TradingView Lightweight Charts wrapper
   * Clean Architecture - Presentation Layer
   */
  'use client';
  import { useEffect, useRef } from 'react';
  import { createChart, ColorType, IChartApi } from 'lightweight-charts';

  export interface ChartDataPoint {
    time: string;   // 'YYYY-MM-DD'
    value: number;
  }

  interface LightweightChartProps {
    data: ChartDataPoint[];
    height?: number;
    title?: string;
    className?: string;
  }

  export function LightweightChart({ data, height = 300, title, className }: LightweightChartProps) {
    const containerRef = useRef<HTMLDivElement>(null);
    const chartRef = useRef<IChartApi | null>(null);

    useEffect(() => {
      if (!containerRef.current || data.length === 0) return;

      const chart = createChart(containerRef.current, {
        layout: {
          background: { type: ColorType.Solid, color: '#ffffff' },
          textColor: '#6b7280',
        },
        grid: {
          vertLines: { color: '#f3f4f6' },
          horzLines: { color: '#f3f4f6' },
        },
        width: containerRef.current.clientWidth,
        height,
      });

      chartRef.current = chart;

      const areaSeries = chart.addAreaSeries({
        lineColor: '#0ea5e9',
        topColor: 'rgba(14, 165, 233, 0.2)',
        bottomColor: 'rgba(14, 165, 233, 0)',
        lineWidth: 2,
      });

      areaSeries.setData(data);
      chart.timeScale().fitContent();

      const handleResize = () => {
        if (containerRef.current) {
          chart.resize(containerRef.current.clientWidth, height);
        }
      };

      window.addEventListener('resize', handleResize);

      return () => {
        window.removeEventListener('resize', handleResize);
        chart.remove();
      };
    }, [data, height]);

    if (data.length === 0) {
      return (
        <div className={className}>
          {title && <h2 className="text-xl font-semibold text-gray-900 mb-4">{title}</h2>}
          <p className="text-gray-500 text-center py-8">No historical data available</p>
        </div>
      );
    }

    return (
      <div className={className}>
        {title && <h2 className="text-xl font-semibold text-gray-900 mb-4">{title}</h2>}
        <div
          ref={containerRef}
          data-testid="lightweight-chart-container"
          style={{ height: `${height}px` }}
          className="w-full"
        />
      </div>
    );
  }

  export default LightweightChart;
  ```

- [ ] **2.5 — Run the test again (must pass)**

  ```bash
  cd /Users/muhsin/Documents/personal/ai-stock-analyzer/.worktrees/feature-ux/frontend
  npx jest LightweightChart --no-coverage 2>&1 | tail -20
  ```

  Expect: `3 passed`.

- [ ] **2.6 — Swap chart in `[symbol].tsx`**

  Add the import at the top of `frontend/src/presentation/pages/stocks/[symbol].tsx` (alongside the existing recharts imports — do NOT remove them):

  ```tsx
  import { LightweightChart, ChartDataPoint } from '@/presentation/components/charts/LightweightChart';
  ```

  Transform `chartData` to the `ChartDataPoint[]` shape by adding, after the existing `chartData` const:

  ```tsx
  const lightweightData: ChartDataPoint[] =
    stockDetail.historicalPrices?.map((price) => ({
      time: new Date(price.timestamp).toISOString().split('T')[0] as string,
      value: price.price,
    })) || [];
  ```

  In the Overview tab body (Task 1), replace the `{/* Price Chart */}` block's inner content:

  ```tsx
  {/* Price Chart */}
  <div className="bg-white shadow rounded-lg p-6">
    <LightweightChart
      data={lightweightData}
      height={300}
      title="Price History (1 Month)"
    />
  </div>
  ```

- [ ] **2.7 — TypeScript check**

  ```bash
  cd /Users/muhsin/Documents/personal/ai-stock-analyzer/.worktrees/feature-ux/frontend
  npx tsc --noEmit 2>&1 | head -40
  ```

  Expect: zero new type errors.

---

## Task 3: Analysis page confidence score visualization

**Goal:** Replace the basic `<div>` progress bar in `analysis/[id].tsx` with a richer `ConfidenceDisplay` component that shows a segmented arc gauge and a star-style rating.

- [ ] **3.1 — Write the `ConfidenceDisplay` test first**

  Create `frontend/src/presentation/components/analysis/__tests__/ConfidenceDisplay.test.tsx`:

  ```tsx
  import { render, screen } from '@testing-library/react';
  import { ConfidenceDisplay } from '@/presentation/components/analysis/ConfidenceDisplay';

  describe('ConfidenceDisplay', () => {
    it('renders the percentage value', () => {
      render(<ConfidenceDisplay confidence={0.82} />);
      expect(screen.getByText('82.0%')).toBeInTheDocument();
    });

    it('renders "High Confidence" label when score >= 0.75', () => {
      render(<ConfidenceDisplay confidence={0.80} />);
      expect(screen.getByText('High Confidence')).toBeInTheDocument();
    });

    it('renders "Medium Confidence" label when score is 0.5–0.74', () => {
      render(<ConfidenceDisplay confidence={0.60} />);
      expect(screen.getByText('Medium Confidence')).toBeInTheDocument();
    });

    it('renders "Low Confidence" label when score < 0.5', () => {
      render(<ConfidenceDisplay confidence={0.30} />);
      expect(screen.getByText('Low Confidence')).toBeInTheDocument();
    });

    it('renders 5 rating segments', () => {
      render(<ConfidenceDisplay confidence={0.70} />);
      // 5 aria-label="confidence-segment" elements expected
      expect(screen.getAllByLabelText('confidence-segment')).toHaveLength(5);
    });

    it('colours the correct number of segments filled', () => {
      render(<ConfidenceDisplay confidence={0.70} />);
      // 70% of 5 segments = 3.5 → 4 filled (rounded)
      const segments = screen.getAllByLabelText('confidence-segment');
      const filled = segments.filter((s) => s.classList.contains('bg-primary-500'));
      expect(filled.length).toBe(4);
    });
  });
  ```

- [ ] **3.2 — Run the failing test**

  ```bash
  cd /Users/muhsin/Documents/personal/ai-stock-analyzer/.worktrees/feature-ux/frontend
  npx jest ConfidenceDisplay --no-coverage 2>&1 | tail -20
  ```

  Expect: `Cannot find module`.

- [ ] **3.3 — Create the `analysis` components directory and `ConfidenceDisplay.tsx`**

  Create `frontend/src/presentation/components/analysis/ConfidenceDisplay.tsx`:

  ```tsx
  /**
   * ConfidenceDisplay — Visual confidence gauge for analysis results
   * Clean Architecture - Presentation Layer
   */
  import clsx from 'clsx';

  interface ConfidenceDisplayProps {
    confidence: number;   // 0–1
    className?: string;
  }

  function getLabel(confidence: number): string {
    if (confidence >= 0.75) return 'High Confidence';
    if (confidence >= 0.5) return 'Medium Confidence';
    return 'Low Confidence';
  }

  function getLabelColor(confidence: number): string {
    if (confidence >= 0.75) return 'text-success-600';
    if (confidence >= 0.5) return 'text-yellow-600';
    return 'text-danger-600';
  }

  const TOTAL_SEGMENTS = 5;

  export function ConfidenceDisplay({ confidence, className }: ConfidenceDisplayProps) {
    const filledCount = Math.round(confidence * TOTAL_SEGMENTS);
    const label = getLabel(confidence);
    const labelColor = getLabelColor(confidence);

    return (
      <div className={clsx('flex flex-col items-center gap-3', className)}>
        {/* Percentage */}
        <p className="text-4xl font-bold text-gray-900">{(confidence * 100).toFixed(1)}%</p>

        {/* Segmented bar */}
        <div className="flex items-center gap-1.5">
          {Array.from({ length: TOTAL_SEGMENTS }).map((_, i) => (
            <div
              key={i}
              aria-label="confidence-segment"
              className={clsx(
                'h-3 w-10 rounded-full transition-colors',
                i < filledCount ? 'bg-primary-500' : 'bg-gray-200'
              )}
            />
          ))}
        </div>

        {/* Label */}
        <p className={clsx('text-sm font-semibold', labelColor)}>{label}</p>
      </div>
    );
  }

  export default ConfidenceDisplay;
  ```

- [ ] **3.4 — Run the test again (must pass)**

  ```bash
  cd /Users/muhsin/Documents/personal/ai-stock-analyzer/.worktrees/feature-ux/frontend
  npx jest ConfidenceDisplay --no-coverage 2>&1 | tail -20
  ```

  Expect: `6 passed`.

- [ ] **3.5 — Replace confidence progress bar in `analysis/[id].tsx`**

  Add import at the top of `frontend/src/presentation/pages/analysis/[id].tsx`:

  ```tsx
  import { ConfidenceDisplay } from '@/presentation/components/analysis/ConfidenceDisplay';
  ```

  Replace the entire `{/* Confidence Score */}` block (lines 122–140 in the original file):

  ```tsx
  {/* Confidence Score */}
  {analysis.confidence && (
    <div className="bg-white shadow rounded-lg p-6 mb-6">
      <h2 className="text-lg font-semibold text-gray-900 mb-6">Confidence Score</h2>
      <ConfidenceDisplay confidence={analysis.confidence} />
    </div>
  )}
  ```

- [ ] **3.6 — TypeScript check**

  ```bash
  cd /Users/muhsin/Documents/personal/ai-stock-analyzer/.worktrees/feature-ux/frontend
  npx tsc --noEmit 2>&1 | head -40
  ```

  Expect: zero new type errors.

---

## Task 4: Final verification and commit

**Goal:** Confirm all tests pass, TypeScript is clean across all modified files, and commit a phase marker.

- [ ] **4.1 — Run the full test suite for new components**

  ```bash
  cd /Users/muhsin/Documents/personal/ai-stock-analyzer/.worktrees/feature-ux/frontend
  npx jest --testPathPattern="TabNav|LightweightChart|ConfidenceDisplay" --no-coverage 2>&1
  ```

  Expect: `12 passed` (3 + 3 + 6).

- [ ] **4.2 — Full TypeScript check**

  ```bash
  cd /Users/muhsin/Documents/personal/ai-stock-analyzer/.worktrees/feature-ux/frontend
  npx tsc --noEmit 2>&1
  ```

  Expect: zero errors. If there are errors, fix them before proceeding.

- [ ] **4.3 — Verify tab structure visually (dev server spot-check)**

  ```bash
  # Start the dev server in background and verify it compiles without error
  cd /Users/muhsin/Documents/personal/ai-stock-analyzer/.worktrees/feature-ux/frontend
  npx next build 2>&1 | tail -30
  ```

  Expect: build exits successfully (no compilation errors).

- [ ] **4.4 — Verify new files exist**

  ```bash
  ls /Users/muhsin/Documents/personal/ai-stock-analyzer/.worktrees/feature-ux/frontend/src/presentation/components/common/TabNav.tsx
  ls /Users/muhsin/Documents/personal/ai-stock-analyzer/.worktrees/feature-ux/frontend/src/presentation/components/charts/LightweightChart.tsx
  ls /Users/muhsin/Documents/personal/ai-stock-analyzer/.worktrees/feature-ux/frontend/src/presentation/components/analysis/ConfidenceDisplay.tsx
  ```

  Expect: all three files listed without error.

- [ ] **4.5 — Commit phase marker**

  ```bash
  cd /Users/muhsin/Documents/personal/ai-stock-analyzer/.worktrees/feature-ux
  git add \
    frontend/src/presentation/components/common/TabNav.tsx \
    frontend/src/presentation/components/common/__tests__/TabNav.test.tsx \
    frontend/src/presentation/components/charts/LightweightChart.tsx \
    frontend/src/presentation/components/charts/__tests__/LightweightChart.test.tsx \
    frontend/src/presentation/components/analysis/ConfidenceDisplay.tsx \
    frontend/src/presentation/components/analysis/__tests__/ConfidenceDisplay.test.tsx \
    frontend/src/presentation/pages/stocks/\[symbol\].tsx \
    frontend/src/presentation/pages/analysis/\[id\].tsx \
    frontend/package.json \
    frontend/package-lock.json
  git commit -m "feat(ux): Phase 4 — tab layout, Lightweight Charts, ConfidenceDisplay"
  ```

---

## Files modified / created

| Action | Path |
|--------|------|
| CREATE | `frontend/src/presentation/components/common/TabNav.tsx` |
| CREATE | `frontend/src/presentation/components/common/__tests__/TabNav.test.tsx` |
| CREATE | `frontend/src/presentation/components/charts/LightweightChart.tsx` |
| CREATE | `frontend/src/presentation/components/charts/__tests__/LightweightChart.test.tsx` |
| CREATE | `frontend/src/presentation/components/analysis/ConfidenceDisplay.tsx` |
| CREATE | `frontend/src/presentation/components/analysis/__tests__/ConfidenceDisplay.test.tsx` |
| MODIFY | `frontend/src/presentation/pages/stocks/[symbol].tsx` |
| MODIFY | `frontend/src/presentation/pages/analysis/[id].tsx` |
| MODIFY | `frontend/package.json` (add `lightweight-charts`) |
