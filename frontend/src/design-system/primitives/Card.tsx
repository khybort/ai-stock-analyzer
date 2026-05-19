import { forwardRef, type HTMLAttributes, type ReactNode } from 'react';
import { cn } from '../utils/cn';

type CardVariant = 'solid' | 'glass' | 'soft' | 'outlined';

interface CardProps extends HTMLAttributes<HTMLDivElement> {
  variant?: CardVariant;
  padded?: boolean;
  innerGlow?: boolean;
  children?: ReactNode;
}

const VARIANT_CLASSES: Record<CardVariant, string> = {
  solid: 'bg-surface-container-low border border-outline-variant',
  glass: 'ds-glass',
  soft: 'bg-surface-container-lowest border border-outline-variant shadow-soft',
  outlined: 'bg-transparent border border-outline-variant',
};

export const Card = forwardRef<HTMLDivElement, CardProps>(function Card(
  { variant = 'solid', padded = true, innerGlow = false, className, children, ...rest },
  ref,
) {
  return (
    <div
      ref={ref}
      className={cn(
        'rounded-2xl',
        VARIANT_CLASSES[variant],
        padded && 'p-[var(--card-padding)]',
        innerGlow && 'ds-inner-glow',
        className,
      )}
      {...rest}
    >
      {children}
    </div>
  );
});

export const CardHeader = forwardRef<HTMLDivElement, HTMLAttributes<HTMLDivElement>>(
  function CardHeader({ className, ...rest }, ref) {
    return (
      <div
        ref={ref}
        className={cn('flex items-start justify-between gap-sm mb-md', className)}
        {...rest}
      />
    );
  },
);

export const CardTitle = forwardRef<HTMLHeadingElement, HTMLAttributes<HTMLHeadingElement>>(
  function CardTitle({ className, ...rest }, ref) {
    return (
      <h3
        ref={ref}
        className={cn('text-headline-sm text-on-surface', className)}
        {...rest}
      />
    );
  },
);

export const CardSubtitle = forwardRef<HTMLParagraphElement, HTMLAttributes<HTMLParagraphElement>>(
  function CardSubtitle({ className, ...rest }, ref) {
    return (
      <p ref={ref} className={cn('text-body-sm text-on-surface-variant', className)} {...rest} />
    );
  },
);

export const CardBody = forwardRef<HTMLDivElement, HTMLAttributes<HTMLDivElement>>(
  function CardBody({ className, ...rest }, ref) {
    return <div ref={ref} className={cn('flex flex-col gap-sm', className)} {...rest} />;
  },
);

export const CardFooter = forwardRef<HTMLDivElement, HTMLAttributes<HTMLDivElement>>(
  function CardFooter({ className, ...rest }, ref) {
    return (
      <div
        ref={ref}
        className={cn(
          'mt-md pt-sm border-t border-outline-variant/40 flex items-center justify-between',
          className,
        )}
        {...rest}
      />
    );
  },
);
