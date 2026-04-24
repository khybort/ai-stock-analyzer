'use client';
import { useEffect, useRef } from 'react';
import { createChart, ColorType, AreaSeries, IChartApi } from 'lightweight-charts';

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

    const areaSeries = chart.addSeries(AreaSeries, {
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
