import { Tab as HUITab, Disclosure as _Disclosure } from '@headlessui/react';
import type { ReactNode } from 'react';
import { Fragment } from 'react';
import { cn } from '../utils/cn';

export interface TabsProps {
  tabs: { id: string; label: ReactNode; icon?: string }[];
  active?: string;
  onChange?: (id: string) => void;
  variant?: 'underline' | 'pills' | 'segmented';
  className?: string;
}

/**
 * Lightweight controlled Tabs renderer (no panels — the consumer renders
 * content based on `active`). Use a Headless UI Tab.Group when you need
 * built-in panel management; this version matches the mockup's range-button
 * patterns precisely.
 */
export function Tabs({
  tabs,
  active,
  onChange,
  variant = 'underline',
  className,
}: TabsProps) {
  const isUnderline = variant === 'underline';
  const isSegmented = variant === 'segmented';

  return (
    <div
      role="tablist"
      className={cn(
        'inline-flex items-center',
        isSegmented && 'gap-1 p-1 bg-surface-container-low rounded-xl border border-outline-variant',
        !isSegmented && 'gap-md',
        className,
      )}
    >
      {tabs.map((t) => {
        const isActive = t.id === active;
        return (
          <button
            key={t.id}
            role="tab"
            type="button"
            aria-selected={isActive}
            onClick={() => onChange?.(t.id)}
            className={cn(
              'inline-flex items-center gap-1.5 transition-colors duration-fast',
              'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2 focus-visible:ring-offset-background',
              isUnderline &&
                cn(
                  'pb-1.5 text-body-md font-semibold',
                  isActive
                    ? 'text-primary border-b-2 border-primary'
                    : 'text-on-surface-variant hover:text-on-surface',
                ),
              variant === 'pills' &&
                cn(
                  'px-3 py-1.5 text-body-sm font-semibold rounded-full',
                  isActive
                    ? 'bg-primary text-on-primary'
                    : 'text-on-surface-variant hover:bg-surface-container-high',
                ),
              isSegmented &&
                cn(
                  'px-3 py-1.5 text-body-sm font-semibold rounded-lg',
                  isActive
                    ? 'bg-primary text-on-primary shadow-raised'
                    : 'text-on-surface-variant hover:bg-surface-container-high',
                ),
            )}
          >
            {t.label}
          </button>
        );
      })}
    </div>
  );
}

// Re-export headless UI Tab API for full panel groups
export const HeadlessTab = HUITab;
export const HeadlessTabFragment = Fragment;
