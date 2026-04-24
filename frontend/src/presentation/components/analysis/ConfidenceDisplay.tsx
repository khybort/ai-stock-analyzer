import clsx from 'clsx';

interface ConfidenceDisplayProps {
  confidence: number;   // 0–1
  className?: string;
}

function getLabel(confidence: number): string {
  if (confidence >= 0.75) return 'High Confidence';
  if (confidence >= 0.5) return 'Medium Confidence';
  return 'Low Confidence';
}

function getLabelColor(confidence: number): string {
  if (confidence >= 0.75) return 'text-green-600';
  if (confidence >= 0.5) return 'text-yellow-600';
  return 'text-red-600';
}

const TOTAL_SEGMENTS = 5;

export function ConfidenceDisplay({ confidence, className }: ConfidenceDisplayProps) {
  const filledCount = Math.round(confidence * TOTAL_SEGMENTS);
  const label = getLabel(confidence);
  const labelColor = getLabelColor(confidence);

  return (
    <div className={clsx('flex flex-col items-center gap-3', className)}>
      <p className="text-4xl font-bold text-gray-900">{(confidence * 100).toFixed(1)}%</p>
      <div className="flex items-center gap-1.5">
        {Array.from({ length: TOTAL_SEGMENTS }).map((_, i) => (
          <div
            key={i}
            aria-label="confidence-segment"
            className={clsx(
              'h-3 w-10 rounded-full transition-colors',
              i < filledCount ? 'bg-blue-500' : 'bg-gray-200'
            )}
          />
        ))}
      </div>
      <p className={clsx('text-sm font-semibold', labelColor)}>{label}</p>
    </div>
  );
}

export default ConfidenceDisplay;
