import { ButtonHTMLAttributes, ReactNode } from "react";

import { cn } from "@/lib/cn";

type Variant = "primary" | "secondary" | "outline" | "danger";
type Size = "sm" | "md" | "lg";

interface Props extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
  size?: Size;
  children: ReactNode;
}

const BASE =
  "inline-flex items-center justify-center rounded-lg font-medium transition-colors duration-150 focus:outline-none focus-visible:ring-2 focus-visible:ring-brand-500/40 disabled:cursor-not-allowed";

const VARIANT: Record<Variant, string> = {
  primary:
    "bg-brand-500 text-white hover:bg-brand-600 disabled:bg-brand-500/40",
  secondary:
    "bg-white text-ink-900 ring-1 ring-slate-900/10 hover:bg-slate-50 disabled:opacity-60",
  outline:
    "bg-transparent text-ink-700 ring-1 ring-slate-300 hover:bg-slate-50 disabled:opacity-60",
  danger:
    "bg-rose-600 text-white hover:bg-rose-700 disabled:bg-rose-600/40",
};

const SIZE: Record<Size, string> = {
  sm: "px-3 py-2 text-sm",
  md: "px-5 py-3 text-sm",
  lg: "px-6 py-3.5 text-base",
};

export const Button = ({
  variant = "primary",
  size = "md",
  className,
  children,
  ...rest
}: Props) => {
  return (
    <button className={cn(BASE, VARIANT[variant], SIZE[size], className)} {...rest}>
      {children}
    </button>
  );
};
