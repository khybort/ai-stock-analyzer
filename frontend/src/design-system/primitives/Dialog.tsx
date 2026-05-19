import { Dialog as HUIDialog, Transition } from '@headlessui/react';
import { Fragment, type ReactNode } from 'react';
import { cn } from '../utils/cn';
import { IconButton } from './IconButton';

interface DialogProps {
  open: boolean;
  onClose: () => void;
  title?: ReactNode;
  description?: ReactNode;
  size?: 'sm' | 'md' | 'lg' | 'xl';
  children?: ReactNode;
  footer?: ReactNode;
}

const SIZE: Record<NonNullable<DialogProps['size']>, string> = {
  sm: 'max-w-md',
  md: 'max-w-lg',
  lg: 'max-w-2xl',
  xl: 'max-w-4xl',
};

export function Dialog({ open, onClose, title, description, size = 'md', children, footer }: DialogProps) {
  return (
    <Transition show={open} as={Fragment}>
      <HUIDialog onClose={onClose} className="relative z-50">
        <Transition.Child
          as={Fragment}
          enter="ease-out duration-base"
          enterFrom="opacity-0"
          enterTo="opacity-100"
          leave="ease-in duration-fast"
          leaveFrom="opacity-100"
          leaveTo="opacity-0"
        >
          <div className="fixed inset-0 bg-background/70 backdrop-blur-sm" aria-hidden="true" />
        </Transition.Child>
        <div className="fixed inset-0 overflow-y-auto p-md flex items-center justify-center">
          <Transition.Child
            as={Fragment}
            enter="ease-out duration-base"
            enterFrom="opacity-0 scale-95"
            enterTo="opacity-100 scale-100"
            leave="ease-in duration-fast"
            leaveFrom="opacity-100 scale-100"
            leaveTo="opacity-0 scale-95"
          >
            <HUIDialog.Panel
              className={cn(
                'w-full bg-surface-container border border-outline-variant rounded-2xl shadow-modal',
                'p-md flex flex-col gap-md',
                SIZE[size],
              )}
            >
              <div className="flex items-start justify-between gap-sm">
                <div className="flex-1">
                  {title ? (
                    <HUIDialog.Title className="text-headline-sm text-on-surface">
                      {title}
                    </HUIDialog.Title>
                  ) : null}
                  {description ? (
                    <HUIDialog.Description className="text-body-sm text-on-surface-variant mt-1">
                      {description}
                    </HUIDialog.Description>
                  ) : null}
                </div>
                <IconButton icon="close" label="Close" onClick={onClose} />
              </div>
              {children ? <div className="flex flex-col gap-sm">{children}</div> : null}
              {footer ? (
                <div className="flex items-center justify-end gap-sm pt-sm border-t border-outline-variant/40">
                  {footer}
                </div>
              ) : null}
            </HUIDialog.Panel>
          </Transition.Child>
        </div>
      </HUIDialog>
    </Transition>
  );
}
