import type { ReactNode } from 'react';
import { cn } from '../utils/cn';
import { MaterialIcon } from '../primitives/MaterialIcon';
import { Badge } from '../primitives/Badge';

interface AIInsightBlockProps {
  title: ReactNode;
  body: ReactNode;
  confidencePct?: number;
  horizonDays?: number;
  modelVersion?: string;
  outlook?: 'bullish' | 'bearish' | 'neutral';
  actions?: ReactNode;
  className?: string;
}

const OUTLOOK_BADGE = {
  bullish: { tone: 'success' as const, label: 'Bullish' },
  bearish: { tone: 'danger' as const, label: 'Bearish' },
  neutral: { tone: 'neutral' as const, label: 'Neutral' },
};

export function AIInsightBlock({
  title,
  body,
  confidencePct,
  horizonDays,
  modelVersion,
  outlook,
  actions,
  className,
}: AIInsightBlockProps) {
  return (
    <section
      aria-label="AI insight"
      className={cn(
        'relative overflow-hidden rounded-2xl ds-glass border-l-4 border-ai-accent',
        'shadow-ai-glow p-md',
        className,
      )}
    >
      <span className="absolute top-2 right-2 text-label-md text-ai-accent/40 uppercase tracking-widest pointer-events-none">
        AI-Generated
      </span>
      <div className="flex items-start gap-sm mb-sm">
        <div className="bg-ai-accent/10 p-2 rounded-xl">
          <MaterialIcon name="psychology" className="text-ai-accent" filled />
        </div>
        <div className="flex-1 min-w-0">
          <h3 className="text-headline-sm text-on-surface">{title}</h3>
          {modelVersion ? (
            <p className="text-label-md text-on-surface-variant uppercase mt-0.5">
              {modelVersion}
            </p>
          ) : null}
        </div>
        {outlook ? (
          <Badge tone={OUTLOOK_BADGE[outlook].tone} icon={outlook === 'bullish' ? 'trending_up' : outlook === 'bearish' ? 'trending_down' : 'horizontal_rule'} filled>
            {OUTLOOK_BADGE[outlook].label}
          </Badge>
        ) : null}
      </div>
      <div className="text-body-md text-on-surface-variant leading-relaxed">{body}</div>
      {(confidencePct != null || horizonDays != null || actions) && (
        <div className="mt-md flex flex-wrap items-center gap-sm">
          {confidencePct != null ? (
            <span className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-ai-accent/10 border border-ai-accent/30 text-label-md">
              <span className="text-ai-accent font-bold uppercase">Confidence</span>
              <span className="text-on-surface font-bold num">{confidencePct.toFixed(1)}%</span>
            </span>
          ) : null}
          {horizonDays != null ? (
            <span className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-primary/10 border border-primary/30 text-label-md">
              <span className="text-primary font-bold uppercase">Horizon</span>
              <span className="text-on-surface font-bold num">{horizonDays} Days</span>
            </span>
          ) : null}
          {actions ? <div className="flex gap-base ml-auto">{actions}</div> : null}
        </div>
      )}
    </section>
  );
}
