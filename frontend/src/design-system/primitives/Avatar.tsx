import { useState } from 'react';
import { cn } from '../utils/cn';

interface AvatarProps {
  src?: string;
  alt?: string;
  name?: string;
  size?: 'sm' | 'md' | 'lg';
  ring?: boolean;
  className?: string;
}

const SIZE: Record<NonNullable<AvatarProps['size']>, string> = {
  sm: 'h-8 w-8 text-body-sm',
  md: 'h-10 w-10 text-body-md',
  lg: 'h-14 w-14 text-headline-sm',
};

function initials(name: string): string {
  return name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? '')
    .join('');
}

export function Avatar({ src, alt, name = '', size = 'md', ring = false, className }: AvatarProps) {
  const [imgError, setImgError] = useState(false);
  const showImg = src && !imgError;

  return (
    <span
      className={cn(
        'inline-flex items-center justify-center overflow-hidden rounded-full',
        'bg-surface-container-high text-on-surface font-bold select-none',
        ring && 'ring-2 ring-primary/40',
        SIZE[size],
        className,
      )}
    >
      {showImg ? (
        // eslint-disable-next-line @next/next/no-img-element
        <img
          src={src}
          alt={alt ?? name}
          className="h-full w-full object-cover"
          onError={() => setImgError(true)}
        />
      ) : (
        <span>{initials(name) || '?'}</span>
      )}
    </span>
  );
}
