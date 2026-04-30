import { InputHTMLAttributes, forwardRef } from "react";

import { cn } from "@/lib/cn";

interface Props extends InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  hint?: string;
  error?: string;
}

const FIELD_BASE =
  "w-full rounded-lg bg-white px-4 py-3 text-base text-ink-900 ring-1 ring-slate-200 transition-shadow duration-150 placeholder:text-ink-300 focus:outline-none focus:ring-2 focus:ring-brand-500/30";

export const Input = forwardRef<HTMLInputElement, Props>(
  ({ label, hint, error, className, id, ...rest }, ref) => {
    const inputId = id ?? rest.name;
    return (
      <label className="flex flex-col gap-1" htmlFor={inputId}>
        {label && <span className="text-sm font-medium text-ink-700">{label}</span>}
        <input
          ref={ref}
          id={inputId}
          className={cn(FIELD_BASE, error && "ring-rose-500/40 focus:ring-rose-500/40", className)}
          aria-invalid={Boolean(error)}
          {...rest}
        />
        {error ? (
          <span className="text-xs text-rose-600" role="alert">
            {error}
          </span>
        ) : hint ? (
          <span className="text-xs text-ink-500">{hint}</span>
        ) : null}
      </label>
    );
  },
);

Input.displayName = "Input";
