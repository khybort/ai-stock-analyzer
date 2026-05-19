import type { ReactNode } from 'react';
import { cn } from '../utils/cn';
import { Badge } from '../primitives/Badge';
import { MaterialIcon } from '../primitives/MaterialIcon';

export type SignalType = 'buy' | 'sell' | 'risk-alert' | 'sentiment-shift' | 'neutral';

interface SignalCardProps {
  type: SignalType;
  title: ReactNode;
  body?: ReactNode;
  symbol?: string;
  target?: string | number;
  support?: string | number;
  score?: string | number;
  timestamp?: string;
  onClick?: () => void;
  className?: string;
}

const TYPE_META: Record<SignalType, { label: string; tone: 'success' | 'danger' | 'warning' | 'ai' | 'neutral'; icon: string }> = {
  buy: { label: 'Buy Signal', tone: 'success', icon: 'trending_up' },
  sell: { label: 'Sell Signal', tone: 'danger', icon: 'trending_down' },
  'risk-alert': { label: 'Risk Alert', tone: 'warning', icon: 'warning' },
  'sentiment-shift': { label: 'Sentiment Shift', tone: 'ai', icon: 'auto_awesome' },
  neutral: { label: 'Neutral', tone: 'neutral', icon: 'horizontal_rule' },
};

export function SignalCard({
  type,
  title,
  body,
  symbol,
  target,
  support,
  score,
  timestamp,
  onClick,
  className,
}: SignalCardProps) {
  const meta = TYPE_META[type];
  const Tag = onClick ? 'button' : 'div';

  return (
    <Tag
      onClick={onClick}
      type={onClick ? 'button' : undefined}
      className={cn(
        'group w-full text-left p-sm rounded-xl border border-outline-variant/40',
        'bg-surface-container-low hover:border-primary/30 hover:bg-surface-container transition-all duration-fast',
        'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2 focus-visible:ring-offset-background',
        className,
      )}
    >
      <div className="flex items-start justify-between mb-xs">
        <Badge tone={meta.tone} icon={meta.icon} size="sm" filled>
          {meta.label}
        </Badge>
        {timestamp ? (
          <span className="text-[10px] text-on-surface-variant">{timestamp}</span>
        ) : null}
      </div>
      <div className="text-body-sm font-bold text-on-surface group-hover:text-primary transition-colors">
        {symbol ? <span className="num mr-1">{symbol}:</span> : null}
        {title}
      </div>
      {body ? <p className="text-body-sm text-on-surface-variant mt-1">{body}</p> : null}
      {(target != null || support != null || score != null) && (
        <div className="mt-2 flex items-center gap-md text-label-md text-on-surface-variant">
          {target != null ? (
            <span className="inline-flex items-center gap-1">
              <MaterialIcon name="my_location" size={14} />
              Target: <span className="num font-bold">{target}</span>
            </span>
          ) : null}
          {support != null ? (
            <span className="inline-flex items-center gap-1">
              <MaterialIcon name="support" size={14} />
              Support: <span className="num font-bold">{support}</span>
            </span>
          ) : null}
          {score != null ? (
            <span className="inline-flex items-center gap-1">
              <MaterialIcon name="leaderboard" size={14} />
              Score: <span className="num font-bold">{score}</span>
            </span>
          ) : null}
        </div>
      )}
    </Tag>
  );
}
