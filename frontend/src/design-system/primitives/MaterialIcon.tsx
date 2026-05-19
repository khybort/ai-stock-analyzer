import type { CSSProperties, HTMLAttributes } from 'react';
import { cn } from '../utils/cn';

interface MaterialIconProps extends Omit<HTMLAttributes<HTMLSpanElement>, 'children'> {
  name: string;
  filled?: boolean;
  weight?: 100 | 200 | 300 | 400 | 500 | 600 | 700;
  grade?: -25 | 0 | 200;
  size?: number;
}

export function MaterialIcon({
  name,
  filled = false,
  weight = 400,
  grade = 0,
  size,
  className,
  style,
  ...rest
}: MaterialIconProps) {
  const variation = `'FILL' ${filled ? 1 : 0}, 'wght' ${weight}, 'GRAD' ${grade}, 'opsz' 24`;
  const combinedStyle: CSSProperties = {
    fontVariationSettings: variation,
    ...(size ? { fontSize: `${size}px` } : null),
    ...style,
  };
  return (
    <span
      aria-hidden="true"
      className={cn('material-symbols-outlined', className)}
      style={combinedStyle}
      {...rest}
    >
      {name}
    </span>
  );
}
