import { forwardRef, type HTMLAttributes, type TableHTMLAttributes } from 'react';
import { cn } from '../utils/cn';

export const Table = forwardRef<HTMLTableElement, TableHTMLAttributes<HTMLTableElement>>(
  function Table({ className, ...rest }, ref) {
    return (
      <div className="overflow-x-auto">
        <table
          ref={ref}
          className={cn('w-full text-left border-collapse text-body-sm', className)}
          {...rest}
        />
      </div>
    );
  },
);

export const THead = forwardRef<HTMLTableSectionElement, HTMLAttributes<HTMLTableSectionElement>>(
  function THead({ className, ...rest }, ref) {
    return (
      <thead
        ref={ref}
        className={cn(
          'bg-surface-container-high/40 border-b border-outline-variant/40',
          className,
        )}
        {...rest}
      />
    );
  },
);

export const TBody = forwardRef<HTMLTableSectionElement, HTMLAttributes<HTMLTableSectionElement>>(
  function TBody({ className, ...rest }, ref) {
    return (
      <tbody
        ref={ref}
        className={cn('divide-y divide-outline-variant/30', className)}
        {...rest}
      />
    );
  },
);

export const TR = forwardRef<HTMLTableRowElement, HTMLAttributes<HTMLTableRowElement>>(
  function TR({ className, ...rest }, ref) {
    return (
      <tr
        ref={ref}
        className={cn(
          'hover:bg-surface-container-high/30 transition-colors duration-fast',
          className,
        )}
        {...rest}
      />
    );
  },
);

export const TH = forwardRef<
  HTMLTableCellElement,
  HTMLAttributes<HTMLTableCellElement>
>(function TH({ className, ...rest }, ref) {
  return (
    <th
      ref={ref}
      scope="col"
      className={cn(
        'px-[var(--table-row-px)] py-3 text-label-md text-on-surface-variant uppercase tracking-wider font-bold',
        className,
      )}
      {...rest}
    />
  );
});

export const TD = forwardRef<
  HTMLTableCellElement,
  HTMLAttributes<HTMLTableCellElement>
>(function TD({ className, ...rest }, ref) {
  return (
    <td
      ref={ref}
      className={cn(
        'px-[var(--table-row-px)] py-[var(--table-row-py)] text-body-sm',
        className,
      )}
      {...rest}
    />
  );
});
