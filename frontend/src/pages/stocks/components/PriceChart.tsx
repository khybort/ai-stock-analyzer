/**
 * Professional Price Chart Component
 * Bloomberg/TradingView style financial chart
 */
import { memo, useState } from 'react';
import {
  ComposedChart,
  Line,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Area,
  AreaChart,
  ReferenceLine,
} from 'recharts';

interface PriceData {
  date: string;
  timestamp?: string;
  price: number;
  open?: number;
  high?: number;
  low?: number;
  close?: number;
  volume?: number;
}

interface PriceChartProps {
  data: PriceData[];
  height?: number;
  showVolume?: boolean;
  chartType?: 'area' | 'candlestick' | 'line';
  priceChange?: number;
}

// Professional tooltip with dark theme
const ProTooltip = ({ active, payload, label }: any) => {
  if (active && payload && payload.length) {
    const data = payload[0].payload;
    const isPositive = (data.close || data.price) >= (data.open || data.price);
    
    return (
      <div className="bg-slate-900/95 backdrop-blur-sm border border-slate-700 rounded-lg p-3 shadow-xl">
        <p className="text-xs text-slate-400 mb-2 font-mono">{label}</p>
        <div className="grid grid-cols-2 gap-x-4 gap-y-1 text-xs">
          {data.open && (
            <>
              <span className="text-slate-400">Open</span>
              <span className="text-white font-mono text-right">${data.open?.toFixed(2)}</span>
            </>
          )}
          {data.high && (
            <>
              <span className="text-slate-400">High</span>
              <span className="text-emerald-400 font-mono text-right">${data.high?.toFixed(2)}</span>
            </>
          )}
          {data.low && (
            <>
              <span className="text-slate-400">Low</span>
              <span className="text-red-400 font-mono text-right">${data.low?.toFixed(2)}</span>
            </>
          )}
          <span className="text-slate-400">Close</span>
          <span className={`font-mono text-right font-semibold ${isPositive ? 'text-emerald-400' : 'text-red-400'}`}>
            ${(data.close || data.price)?.toFixed(2)}
          </span>
          {data.volume && (
            <>
              <span className="text-slate-400">Volume</span>
              <span className="text-blue-400 font-mono text-right">
                {(data.volume / 1000000).toFixed(2)}M
              </span>
            </>
          )}
        </div>
      </div>
    );
  }
  return null;
};

const PriceChart = memo(({ 
  data, 
  height = 320, 
  showVolume = true,
  chartType = 'area',
  priceChange = 0
}: PriceChartProps) => {
  if (!data || data.length === 0) {
    return (
      <div className="flex items-center justify-center bg-slate-900 rounded-lg" style={{ height }}>
        <div className="text-center">
          <div className="text-4xl mb-2">📊</div>
          <p className="text-slate-400">No chart data available</p>
        </div>
      </div>
    );
  }

  // Calculate price range for Y-axis
  const prices = data.map(d => d.price || d.close || 0).filter(p => p > 0);
  const allPrices = data.flatMap(d => [d.high, d.low, d.price, d.close].filter(Boolean)) as number[];
  const minPrice = Math.min(...allPrices) * 0.995;
  const maxPrice = Math.max(...allPrices) * 1.005;
  
  // Calculate volume range
  const volumes = data.map(d => d.volume || 0);
  const maxVolume = Math.max(...volumes);

  // Determine chart color based on price change
  const isPositive = priceChange >= 0;
  const chartColor = isPositive ? '#10b981' : '#ef4444';
  const gradientId = isPositive ? 'gradientGreen' : 'gradientRed';

  // First price for reference line
  const firstPrice = data[0]?.price || data[0]?.open || 0;

  return (
    <div className="bg-slate-900 rounded-xl p-4">
      {/* Main Price Chart */}
      <ResponsiveContainer width="100%" height={showVolume ? height - 80 : height}>
        <AreaChart data={data} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
          <defs>
            <linearGradient id="gradientGreen" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#10b981" stopOpacity={0.4} />
              <stop offset="100%" stopColor="#10b981" stopOpacity={0} />
            </linearGradient>
            <linearGradient id="gradientRed" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#ef4444" stopOpacity={0.4} />
              <stop offset="100%" stopColor="#ef4444" stopOpacity={0} />
            </linearGradient>
          </defs>
          <CartesianGrid 
            strokeDasharray="1 4" 
            stroke="#334155" 
            vertical={false}
          />
          <XAxis
            dataKey="date"
            tick={{ fontSize: 10, fill: '#64748b' }}
            tickLine={false}
            axisLine={{ stroke: '#334155' }}
            interval="preserveStartEnd"
            minTickGap={50}
          />
          <YAxis
            domain={[minPrice, maxPrice]}
            tick={{ fontSize: 10, fill: '#64748b' }}
            tickLine={false}
            axisLine={false}
            orientation="right"
            tickFormatter={(value) => `$${value.toFixed(2)}`}
            width={70}
          />
          <Tooltip content={<ProTooltip />} />
          <ReferenceLine 
            y={firstPrice} 
            stroke="#475569" 
            strokeDasharray="3 3"
            strokeWidth={1}
          />
          <Area
            type="monotone"
            dataKey="price"
            stroke={chartColor}
            strokeWidth={2}
            fillOpacity={1}
            fill={`url(#${gradientId})`}
            dot={false}
            activeDot={{ 
              r: 4, 
              fill: chartColor, 
              stroke: '#fff',
              strokeWidth: 2
            }}
          />
        </AreaChart>
      </ResponsiveContainer>

      {/* Volume Chart */}
      {showVolume && (
        <ResponsiveContainer width="100%" height={60}>
          <ComposedChart data={data} margin={{ top: 5, right: 10, left: 0, bottom: 0 }}>
            <XAxis dataKey="date" hide />
            <YAxis 
              domain={[0, maxVolume * 1.2]} 
              hide 
              orientation="right"
            />
            <Bar 
              dataKey="volume" 
              fill="#3b82f6"
              opacity={0.5}
              radius={[2, 2, 0, 0]}
            />
          </ComposedChart>
        </ResponsiveContainer>
      )}
    </div>
  );
});

PriceChart.displayName = 'PriceChart';

export default PriceChart;
