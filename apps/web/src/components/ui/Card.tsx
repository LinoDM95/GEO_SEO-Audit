import { HTMLAttributes, ReactNode } from "react";

import { cn } from "@/lib/cn";

type Variant = "default" | "accent" | "embedded";

interface Props extends HTMLAttributes<HTMLDivElement> {
  children: ReactNode;
  variant?: Variant;
  padding?: "none" | "sm" | "md" | "lg";
}

const VARIANT: Record<Variant, string> = {
  default:
    "bg-white ring-1 ring-slate-900/5 shadow-[0_2px_8px_rgb(0,0,0,0.04)]",
  accent:
    "bg-white ring-1 ring-brand-500/20 shadow-[0_8px_24px_rgba(0,0,0,0.06)]",
  embedded:
    "bg-slate-50/50 ring-1 ring-inset ring-slate-900/5",
};

const PADDING = {
  none: "",
  sm: "p-4",
  md: "p-6",
  lg: "p-8",
};

export const Card = ({
  children,
  className,
  variant = "default",
  padding = "md",
  ...rest
}: Props) => {
  return (
    <div className={cn("rounded-2xl", VARIANT[variant], PADDING[padding], className)} {...rest}>
      {children}
    </div>
  );
};
