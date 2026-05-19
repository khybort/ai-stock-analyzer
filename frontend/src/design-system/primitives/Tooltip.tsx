import { cloneElement, useState, type ReactElement } from 'react';
import { cn } from '../utils/cn';

interface TooltipProps {
  content: string;
  side?: 'top' | 'bottom' | 'left' | 'right';
  children: ReactElement;
  className?: string;
}

const SIDE: Record<NonNullable<TooltipProps['side']>, string> = {
  top: 'bottom-full mb-2 left-1/2 -translate-x-1/2',
  bottom: 'top-full mt-2 left-1/2 -translate-x-1/2',
  left: 'right-full mr-2 top-1/2 -translate-y-1/2',
  right: 'left-full ml-2 top-1/2 -translate-y-1/2',
};

/**
 * Minimal CSS-driven tooltip. For complex placement (e.g. inside scroll
 * containers), use a Floating UI-backed Popover instead.
 */
export function Tooltip({ content, side = 'top', children, className }: TooltipProps) {
  const [open, setOpen] = useState(false);
  return (
    <span className="relative inline-flex">
      {cloneElement(children, {
        onMouseEnter: () => setOpen(true),
        onMouseLeave: () => setOpen(false),
        onFocus: () => setOpen(true),
        onBlur: () => setOpen(false),
        'aria-describedby': open ? 'tooltip' : undefined,
      } as object)}
      {open && content ? (
        <span
          role="tooltip"
          className={cn(
            'absolute z-50 px-2 py-1 text-body-sm rounded-md whitespace-nowrap',
            'bg-inverse-surface text-inverse-on-surface shadow-popover',
            SIDE[side],
            className,
          )}
        >
          {content}
        </span>
      ) : null}
    </span>
  );
}
