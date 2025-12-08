/**
 * Price Chart Component - Lazy Loaded
 * Uses Recharts for rendering
 */
import { memo } from 'react';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Area,
  AreaChart,
} from 'recharts';

interface PriceChartProps {
  data: Array<{
    date: string;
    price: number;
    open?: number;
    high?: number;
    low?: number;
    close?: number;
  }>;
  height?: number;
}

const CustomTooltip = ({ active, payload, label }: any) => {
  if (active && payload && payload.length) {
    const data = payload[0].payload;
    return (
      <div className="bg-white shadow-lg rounded-lg border border-gray-200 p-3">
        <p className="font-semibold text-gray-900">{label}</p>
        <div className="mt-1 space-y-1 text-sm">
          <p className="text-indigo-600">
            Price: <span className="font-medium">${data.price?.toFixed(2)}</span>
          </p>
          {data.open && (
            <p className="text-gray-600">
              Open: ${data.open?.toFixed(2)}
            </p>
          )}
          {data.high && (
            <p className="text-emerald-600">
              High: ${data.high?.toFixed(2)}
            </p>
          )}
          {data.low && (
            <p className="text-red-600">
              Low: ${data.low?.toFixed(2)}
            </p>
          )}
        </div>
      </div>
    );
  }
  return null;
};

const PriceChart = memo(({ data, height = 280 }: PriceChartProps) => {
  if (!data || data.length === 0) {
    return (
      <div className="flex items-center justify-center h-64 text-gray-500">
        No chart data available
      </div>
    );
  }

  // Calculate min/max for better Y-axis scaling
  const prices = data.map(d => d.price).filter(p => p != null);
  const minPrice = Math.min(...prices) * 0.99;
  const maxPrice = Math.max(...prices) * 1.01;

  return (
    <ResponsiveContainer width="100%" height={height}>
      <AreaChart data={data} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
        <defs>
          <linearGradient id="colorPrice" x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%" stopColor="#6366f1" stopOpacity={0.3} />
            <stop offset="95%" stopColor="#6366f1" stopOpacity={0} />
          </linearGradient>
        </defs>
        <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
        <XAxis
          dataKey="date"
          tick={{ fontSize: 11, fill: '#9ca3af' }}
          tickLine={false}
          axisLine={{ stroke: '#e5e7eb' }}
        />
        <YAxis
          domain={[minPrice, maxPrice]}
          tick={{ fontSize: 11, fill: '#9ca3af' }}
          tickLine={false}
          axisLine={{ stroke: '#e5e7eb' }}
          tickFormatter={(value) => `$${value.toFixed(0)}`}
        />
        <Tooltip content={<CustomTooltip />} />
        <Area
          type="monotone"
          dataKey="price"
          stroke="#6366f1"
          strokeWidth={2}
          fillOpacity={1}
          fill="url(#colorPrice)"
        />
      </AreaChart>
    </ResponsiveContainer>
  );
});

PriceChart.displayName = 'PriceChart';

export default PriceChart;

