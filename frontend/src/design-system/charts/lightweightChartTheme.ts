import { ColorType, type ChartOptions, type DeepPartial } from 'lightweight-charts';
import type { ChartTokens } from './chartTokens';

/**
 * Produces a TradingView Lightweight Charts options object from design-system
 * tokens. Returns a `DeepPartial<ChartOptions>` suitable for `createChart`
 * and `applyOptions`.
 */
export function lightweightChartTheme(t: ChartTokens): DeepPartial<ChartOptions> {
  return {
    layout: {
      background: { type: ColorType.Solid, color: 'transparent' },
      textColor: t.axisLabel,
      attributionLogo: false,
    },
    grid: {
      vertLines: { color: hexWithAlpha(t.gridLine, 0.25) },
      horzLines: { color: hexWithAlpha(t.gridLine, 0.25) },
    },
    rightPriceScale: {
      borderColor: hexWithAlpha(t.gridLine, 0.5),
    },
    timeScale: {
      borderColor: hexWithAlpha(t.gridLine, 0.5),
    },
    crosshair: {
      vertLine: { color: t.crosshair, labelBackgroundColor: t.crosshair },
      horzLine: { color: t.crosshair, labelBackgroundColor: t.crosshair },
    },
  };
}

export function lightweightAreaSeriesTheme(t: ChartTokens, direction: 'up' | 'down' | 'flat' = 'flat') {
  const accent = direction === 'up' ? t.priceUp : direction === 'down' ? t.priceDown : t.primary;
  return {
    lineColor: accent,
    topColor: hexWithAlpha(accent, 0.35),
    bottomColor: hexWithAlpha(accent, 0),
    lineWidth: 2 as const,
  };
}

function hexWithAlpha(color: string, alpha: number): string {
  // Allow rgb/rgba/hex; convert hex#RRGGBB to rgba.
  if (color.startsWith('#') && color.length === 7) {
    const r = parseInt(color.slice(1, 3), 16);
    const g = parseInt(color.slice(3, 5), 16);
    const b = parseInt(color.slice(5, 7), 16);
    return `rgba(${r}, ${g}, ${b}, ${alpha})`;
  }
  if (color.startsWith('rgb(')) {
    return color.replace('rgb(', 'rgba(').replace(')', `, ${alpha})`);
  }
  return color;
}
