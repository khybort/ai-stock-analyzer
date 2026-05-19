'use client';
import { useEffect, useRef } from 'react';
import { createChart, AreaSeries, type IChartApi, type ISeriesApi } from 'lightweight-charts';
import {
  lightweightChartTheme,
  lightweightAreaSeriesTheme,
  readChartTokens,
  watchTheme,
} from '@/design-system/charts';

export interface ChartDataPoint {
  time: string; // 'YYYY-MM-DD'
  value: number;
}

interface LightweightChartProps {
  data: ChartDataPoint[];
  height?: number;
  title?: string;
  className?: string;
}

function direction(data: ChartDataPoint[]): 'up' | 'down' | 'flat' {
  if (data.length < 2) return 'flat';
  const first = data[0].value;
  const last = data[data.length - 1].value;
  if (last > first) return 'up';
  if (last < first) return 'down';
  return 'flat';
}

export function LightweightChart({ data, height = 300, title, className }: LightweightChartProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const seriesRef = useRef<ISeriesApi<'Area'> | null>(null);

  useEffect(() => {
    if (!containerRef.current || data.length === 0) return;

    const tokens = readChartTokens();
    const dir = direction(data);

    const chart = createChart(containerRef.current, {
      ...lightweightChartTheme(tokens),
      width: containerRef.current.clientWidth,
      height,
    });

    chartRef.current = chart;
    const areaSeries = chart.addSeries(AreaSeries, lightweightAreaSeriesTheme(tokens, dir));
    seriesRef.current = areaSeries;
    areaSeries.setData(data);
    chart.timeScale().fitContent();

    const handleResize = () => {
      if (containerRef.current) {
        chart.resize(containerRef.current.clientWidth, height);
      }
    };
    window.addEventListener('resize', handleResize);

    // Re-theme on theme/density/brand change.
    const unwatch = watchTheme((next) => {
      chart.applyOptions(lightweightChartTheme(next));
      areaSeries.applyOptions(lightweightAreaSeriesTheme(next, dir));
    });

    return () => {
      window.removeEventListener('resize', handleResize);
      unwatch();
      chart.remove();
    };
  }, [data, height]);

  if (data.length === 0) {
    return (
      <div className={className}>
        {title && <h2 className="text-headline-sm text-on-surface mb-md">{title}</h2>}
        <p className="text-on-surface-variant text-center py-lg">No historical data available</p>
      </div>
    );
  }

  return (
    <div className={className}>
      {title && <h2 className="text-headline-sm text-on-surface mb-md">{title}</h2>}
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
