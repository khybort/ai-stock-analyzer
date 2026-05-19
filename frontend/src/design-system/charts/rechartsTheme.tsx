import type { CSSProperties } from 'react';
import { CartesianGrid, Tooltip, XAxis, YAxis } from 'recharts';
import type { ChartTokens } from './chartTokens';

export interface ThemedChartProps {
  tokens: ChartTokens;
}

export function ThemedCartesianGrid({ tokens }: ThemedChartProps) {
  return (
    <CartesianGrid
      stroke={tokens.gridLine}
      strokeDasharray="3 3"
      strokeOpacity={0.25}
      vertical={false}
    />
  );
}

export function ThemedXAxis({
  tokens,
  ...rest
}: ThemedChartProps & React.ComponentProps<typeof XAxis>) {
  return (
    <XAxis
      stroke={tokens.axis}
      tick={{ fill: tokens.axisLabel, fontSize: 11 }}
      tickLine={false}
      axisLine={{ stroke: tokens.gridLine, strokeOpacity: 0.4 }}
      {...rest}
    />
  );
}

export function ThemedYAxis({
  tokens,
  ...rest
}: ThemedChartProps & React.ComponentProps<typeof YAxis>) {
  return (
    <YAxis
      stroke={tokens.axis}
      tick={{ fill: tokens.axisLabel, fontSize: 11 }}
      tickLine={false}
      axisLine={false}
      {...rest}
    />
  );
}

export function ThemedTooltip({ tokens, ...rest }: ThemedChartProps & React.ComponentProps<typeof Tooltip>) {
  const contentStyle: CSSProperties = {
    backgroundColor: tokens.tooltipBg,
    color: tokens.tooltipFg,
    border: `1px solid ${tokens.tooltipBorder}`,
    borderRadius: 12,
    padding: 12,
    boxShadow: '0 8px 24px rgba(0, 0, 0, 0.25)',
  };
  const labelStyle: CSSProperties = {
    color: tokens.axisLabel,
    fontWeight: 600,
    marginBottom: 4,
  };
  const itemStyle: CSSProperties = {
    color: tokens.tooltipFg,
    fontVariantNumeric: 'tabular-nums',
  };
  return (
    <Tooltip
      cursor={{ stroke: tokens.crosshair, strokeOpacity: 0.4 }}
      contentStyle={contentStyle}
      labelStyle={labelStyle}
      itemStyle={itemStyle}
      {...rest}
    />
  );
}
