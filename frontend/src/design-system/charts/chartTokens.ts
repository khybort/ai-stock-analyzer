/**
 * Resolves design-system CSS variables to concrete colors at runtime.
 *
 * Both chart libraries (TradingView Lightweight + Recharts) consume the
 * same token contract, so a theme/density switch produces identical
 * visual behavior across libraries.
 */

export interface ChartTokens {
  background: string;
  gridLine: string;
  axis: string;
  axisLabel: string;
  crosshair: string;
  priceUp: string;
  priceDown: string;
  priceFlat: string;
  series: string[];
  tooltipBg: string;
  tooltipFg: string;
  tooltipBorder: string;
  aiAccent: string;
  primary: string;
}

function readVar(name: string, fallback: string): string {
  if (typeof window === 'undefined') return fallback;
  const v = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  return v || fallback;
}

/**
 * Reads the current document's tokens. Re-run after a theme switch
 * to refresh derived values.
 */
export function readChartTokens(): ChartTokens {
  return {
    background: readVar('--color-surface-container-low', '#131b2e'),
    gridLine: readVar('--color-outline-variant', '#434656'),
    axis: readVar('--color-outline', '#8d90a2'),
    axisLabel: readVar('--color-on-surface-variant', '#c3c5d9'),
    crosshair: readVar('--color-primary', '#b7c4ff'),
    priceUp: readVar('--color-price-up', '#10b981'),
    priceDown: readVar('--color-price-down', '#f43f5e'),
    priceFlat: readVar('--color-price-flat', '#94a3b8'),
    primary: readVar('--color-primary', '#b7c4ff'),
    aiAccent: readVar('--color-ai-accent', '#8b5cf6'),
    tooltipBg: readVar('--color-surface-container', '#171f33'),
    tooltipFg: readVar('--color-on-surface', '#dae2fd'),
    tooltipBorder: readVar('--color-outline-variant', '#434656'),
    series: [
      readVar('--color-primary', '#b7c4ff'),
      readVar('--color-ai-accent', '#8b5cf6'),
      readVar('--color-secondary', '#c0c1ff'),
      readVar('--color-tertiary', '#cebdff'),
      readVar('--color-price-up', '#10b981'),
      readVar('--color-price-down', '#f43f5e'),
      readVar('--color-price-flat', '#94a3b8'),
      readVar('--color-mesh-lavender', '#c4b5fd'),
    ],
  };
}

/**
 * Subscribes to theme changes (dark class on <html> + data-density attr)
 * and triggers `onChange` so consumers can rebuild themed instances.
 */
export function watchTheme(onChange: (tokens: ChartTokens) => void): () => void {
  if (typeof window === 'undefined') return () => undefined;
  const root = document.documentElement;
  const fire = () => onChange(readChartTokens());
  const obs = new MutationObserver(fire);
  obs.observe(root, { attributes: true, attributeFilter: ['class', 'data-density', 'data-brand'] });
  return () => obs.disconnect();
}
