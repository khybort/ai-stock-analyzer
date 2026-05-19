import clsx, { type ClassValue } from 'clsx';

/**
 * Class-name joiner used by every design-system component.
 * Wrapper around clsx so we can swap in tailwind-merge later if conflicts arise.
 */
export function cn(...inputs: ClassValue[]): string {
  return clsx(inputs);
}
