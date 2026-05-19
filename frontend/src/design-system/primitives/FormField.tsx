import { createContext, useContext, useId, type ReactNode } from 'react';
import { cn } from '../utils/cn';

interface FormFieldContextValue {
  id: string;
  describedById?: string;
  errorId?: string;
  invalid?: boolean;
  required?: boolean;
}

const FormFieldContext = createContext<FormFieldContextValue | null>(null);

interface FormFieldProps {
  label?: ReactNode;
  description?: ReactNode;
  error?: ReactNode;
  required?: boolean;
  children: (ctx: FormFieldContextValue) => ReactNode;
  className?: string;
}

export function FormField({
  label,
  description,
  error,
  required,
  className,
  children,
}: FormFieldProps) {
  const id = useId();
  const describedById = description ? `${id}-desc` : undefined;
  const errorId = error ? `${id}-err` : undefined;
  const invalid = Boolean(error);

  const ctx: FormFieldContextValue = { id, describedById, errorId, invalid, required };

  return (
    <FormFieldContext.Provider value={ctx}>
      <div className={cn('flex flex-col gap-1.5', className)}>
        {label ? (
          <label htmlFor={id} className="text-label-md text-on-surface-variant">
            {label}
            {required ? <span className="text-error ml-0.5">*</span> : null}
          </label>
        ) : null}
        {children(ctx)}
        {description && !error ? (
          <p id={describedById} className="text-body-sm text-on-surface-variant">
            {description}
          </p>
        ) : null}
        {error ? (
          <p id={errorId} className="text-body-sm text-error">
            {error}
          </p>
        ) : null}
      </div>
    </FormFieldContext.Provider>
  );
}

export function useFormField() {
  return useContext(FormFieldContext);
}
