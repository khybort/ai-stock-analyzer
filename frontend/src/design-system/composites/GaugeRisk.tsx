import { cn } from '../utils/cn';

interface GaugeRiskProps {
  /** 0–100 */
  value: number;
  label?: string;
  size?: number;
  className?: string;
}

export function GaugeRisk({
  value,
  label = 'Volatility Score',
  size = 240,
  className,
}: GaugeRiskProps) {
  const clamped = Math.max(0, Math.min(100, value));
  const radius = size / 2 - 12;
  const cx = size / 2;
  const cy = size / 2 + radius / 2;
  const startAngle = Math.PI;
  const endAngle = 0;
  const valueAngle = startAngle - (clamped / 100) * (startAngle - endAngle);

  const arc = (a1: number, a2: number) => {
    const x1 = cx + radius * Math.cos(a1);
    const y1 = cy + radius * Math.sin(a1);
    const x2 = cx + radius * Math.cos(a2);
    const y2 = cy + radius * Math.sin(a2);
    const largeArc = a1 - a2 > Math.PI ? 1 : 0;
    return `M ${x1} ${y1} A ${radius} ${radius} 0 ${largeArc} 1 ${x2} ${y2}`;
  };

  const needleX = cx + (radius - 4) * Math.cos(valueAngle);
  const needleY = cy + (radius - 4) * Math.sin(valueAngle);
  const fillId = `gauge-grad-${Math.round(value * 100)}`;

  return (
    <div className={cn('flex flex-col items-center gap-sm', className)}>
      <svg width={size} height={size / 1.7} viewBox={`0 0 ${size} ${size / 1.7}`}>
        <defs>
          <linearGradient id={fillId} x1="0%" x2="100%">
            <stop offset="0%" stopColor="var(--color-price-up)" />
            <stop offset="50%" stopColor="var(--color-ai-accent)" />
            <stop offset="100%" stopColor="var(--color-price-down)" />
          </linearGradient>
        </defs>
        <path
          d={arc(startAngle, endAngle)}
          stroke="var(--color-surface-container-high)"
          strokeWidth={20}
          fill="transparent"
          strokeLinecap="round"
        />
        <path
          d={arc(startAngle, valueAngle)}
          stroke={`url(#${fillId})`}
          strokeWidth={20}
          fill="transparent"
          strokeLinecap="round"
        />
        <line
          x1={cx}
          y1={cy}
          x2={needleX}
          y2={needleY}
          stroke="var(--color-on-surface)"
          strokeWidth={3}
          strokeLinecap="round"
        />
        <circle cx={cx} cy={cy} r={6} fill="var(--color-on-surface)" />
      </svg>
      <div className="-mt-md text-center">
        <div className="text-data-lg text-on-surface font-bold num">
          {Math.round(clamped)}
        </div>
        <div className="text-label-caps text-on-surface-variant uppercase tracking-widest mt-1">
          {label}
        </div>
      </div>
      <div className="flex justify-between w-full max-w-[240px] text-label-md text-on-surface-variant">
        <span>Conservative</span>
        <span>Aggressive</span>
      </div>
    </div>
  );
}
