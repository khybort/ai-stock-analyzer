import { useMemo } from 'react';
import { cn } from '../utils/cn';

interface AllocationSegment {
  label: string;
  value: number;
  /** A token name (without the var() wrapper), e.g. "primary", "ai-accent", or any css color. */
  color: string;
}

interface DonutAllocationProps {
  segments: AllocationSegment[];
  size?: number;
  thickness?: number;
  centerLabel?: string;
  centerValue?: string;
  centerSub?: string;
  showLegend?: boolean;
  className?: string;
}

function resolveColor(name: string) {
  if (name.startsWith('#') || name.startsWith('rgb') || name.startsWith('hsl')) return name;
  return `var(--color-${name})`;
}

export function DonutAllocation({
  segments,
  size = 224,
  thickness = 24,
  centerLabel,
  centerValue,
  centerSub,
  showLegend = true,
  className,
}: DonutAllocationProps) {
  const radius = (size - thickness) / 2;
  const circumference = 2 * Math.PI * radius;
  const total = segments.reduce((sum, s) => sum + s.value, 0) || 1;

  const arcs = useMemo(() => {
    let acc = 0;
    return segments.map((seg) => {
      const pct = seg.value / total;
      const dash = pct * circumference;
      const offset = -acc * circumference;
      acc += pct;
      return { ...seg, dash, offset };
    });
  }, [segments, circumference, total]);

  return (
    <div className={cn('flex flex-col items-center gap-md', className)}>
      <div className="relative" style={{ width: size, height: size }}>
        <svg width={size} height={size} className="-rotate-90">
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="transparent"
            stroke="currentColor"
            strokeWidth={thickness}
            className="text-surface-container-high"
          />
          {arcs.map((arc, i) => (
            <circle
              key={i}
              cx={size / 2}
              cy={size / 2}
              r={radius}
              fill="transparent"
              stroke={resolveColor(arc.color)}
              strokeWidth={thickness}
              strokeDasharray={`${arc.dash} ${circumference - arc.dash}`}
              strokeDashoffset={arc.offset}
              strokeLinecap="butt"
            />
          ))}
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
          {centerLabel ? (
            <span className="text-label-caps text-on-surface-variant uppercase">{centerLabel}</span>
          ) : null}
          {centerValue ? (
            <span className="text-data-lg text-on-surface font-bold num">{centerValue}</span>
          ) : null}
          {centerSub ? (
            <span className="text-body-sm text-price-up font-bold mt-1">{centerSub}</span>
          ) : null}
        </div>
      </div>
      {showLegend ? (
        <ul className="grid grid-cols-1 sm:grid-cols-2 gap-2 w-full max-w-md">
          {segments.map((seg) => {
            const pct = (seg.value / total) * 100;
            return (
              <li
                key={seg.label}
                className="flex items-center justify-between px-3 py-2 rounded-lg bg-surface-container-high/40 border border-outline-variant/30"
              >
                <span className="flex items-center gap-2 text-body-sm">
                  <span
                    className="w-2.5 h-2.5 rounded-full"
                    style={{ background: resolveColor(seg.color) }}
                  />
                  {seg.label}
                </span>
                <span className="text-data-md text-on-surface-variant num">
                  {pct.toFixed(1)}%
                </span>
              </li>
            );
          })}
        </ul>
      ) : null}
    </div>
  );
}
