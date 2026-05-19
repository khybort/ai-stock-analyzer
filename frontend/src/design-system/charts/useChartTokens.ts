import { useEffect, useState } from 'react';
import { readChartTokens, watchTheme, type ChartTokens } from './chartTokens';

/**
 * React hook returning the current design-system chart tokens.
 * Re-renders when the theme / density / brand changes.
 */
export function useChartTokens(): ChartTokens {
  const [tokens, setTokens] = useState<ChartTokens>(() =>
    typeof window === 'undefined'
      ? // SSR-safe placeholder (matches the dark mockup defaults)
        ({
          background: '#131b2e',
          gridLine: '#434656',
          axis: '#8d90a2',
          axisLabel: '#c3c5d9',
          crosshair: '#b7c4ff',
          priceUp: '#10b981',
          priceDown: '#f43f5e',
          priceFlat: '#94a3b8',
          primary: '#b7c4ff',
          aiAccent: '#8b5cf6',
          tooltipBg: '#171f33',
          tooltipFg: '#dae2fd',
          tooltipBorder: '#434656',
          series: ['#b7c4ff', '#8b5cf6', '#c0c1ff', '#cebdff', '#10b981', '#f43f5e', '#94a3b8', '#c4b5fd'],
        } satisfies ChartTokens)
      : readChartTokens(),
  );

  useEffect(() => {
    setTokens(readChartTokens());
    return watchTheme(setTokens);
  }, []);

  return tokens;
}
