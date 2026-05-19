import { Badge, type BadgeTone } from '../primitives/Badge';

export type Recommendation = 'BUY' | 'SELL' | 'HOLD' | 'STRONG_BUY' | 'STRONG_SELL';

interface RecommendationBadgeProps {
  recommendation: Recommendation;
  score?: number;
  className?: string;
}

const REC_TO_TONE: Record<Recommendation, BadgeTone> = {
  BUY: 'buy',
  STRONG_BUY: 'buy',
  SELL: 'sell',
  STRONG_SELL: 'sell',
  HOLD: 'hold',
};

const REC_TO_ICON: Record<Recommendation, string> = {
  BUY: 'trending_up',
  STRONG_BUY: 'rocket_launch',
  SELL: 'trending_down',
  STRONG_SELL: 'warning',
  HOLD: 'horizontal_rule',
};

const LABEL: Record<Recommendation, string> = {
  BUY: 'Buy',
  STRONG_BUY: 'Strong Buy',
  SELL: 'Sell',
  STRONG_SELL: 'Strong Sell',
  HOLD: 'Hold',
};

export function RecommendationBadge({ recommendation, score, className }: RecommendationBadgeProps) {
  return (
    <Badge
      tone={REC_TO_TONE[recommendation]}
      icon={REC_TO_ICON[recommendation]}
      filled
      className={className}
    >
      {LABEL[recommendation]}
      {score != null ? <span className="ml-1.5 opacity-75 num">{score}</span> : null}
    </Badge>
  );
}
