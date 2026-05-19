import { useMemo } from 'react';
import { cn } from '../utils/cn';

interface SparklineMiniProps {
  data: number[];
  width?: number;
  height?: number;
  direction?: 'up' | 'down' | 'flat' | 'auto';
  fill?: boolean;
  className?: string;
}

function detectDirection(data: number[]): 'up' | 'down' | 'flat' {
  if (data.length < 2) return 'flat';
  const first = data[0];
  const last = data[data.length - 1];
  if (last > first) return 'up';
  if (last < first) return 'down';
  return 'flat';
}

const COLOR = {
  up: 'text-price-up',
  down: 'text-price-down',
  flat: 'text-price-flat',
} as const;

export function SparklineMini({
  data,
  width = 120,
  height = 32,
  direction = 'auto',
  fill = true,
  className,
}: SparklineMiniProps) {
  const dir = direction === 'auto' ? detectDirection(data) : direction;
  const { path, area } = useMemo(() => {
    if (data.length === 0) return { path: '', area: '' };
    const min = Math.min(...data);
    const max = Math.max(...data);
    const range = max - min || 1;
    const stepX = data.length > 1 ? width / (data.length - 1) : width;
    const pts = data.map((v, i) => {
      const x = i * stepX;
      const y = height - ((v - min) / range) * height;
      return [x, y] as const;
    });
    const path = pts.map(([x, y], i) => `${i === 0 ? 'M' : 'L'} ${x.toFixed(2)} ${y.toFixed(2)}`).join(' ');
    const area = `${path} L ${width.toFixed(2)} ${height} L 0 ${height} Z`;
    return { path, area };
  }, [data, width, height]);

  return (
    <svg
      className={cn(COLOR[dir], className)}
      width={width}
      height={height}
      viewBox={`0 0 ${width} ${height}`}
      preserveAspectRatio="none"
      aria-hidden="true"
    >
      {fill ? <path d={area} fill="currentColor" fillOpacity={0.15} /> : null}
      <path d={path} fill="none" stroke="currentColor" strokeWidth={1.5} strokeLinecap="round" />
    </svg>
  );
}
