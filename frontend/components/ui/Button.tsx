"use client";

import clsx from "clsx";
import type { ButtonHTMLAttributes } from "react";

type Variant = "primary" | "ghost" | "accent";

const VARIANT: Record<Variant, string> = {
  primary: "bg-ink text-bg border-ink hover:bg-accent hover:border-accent",
  accent: "bg-accent text-bg border-accent hover:bg-accent-ink hover:border-accent-ink",
  ghost: "bg-transparent text-ink-2 border-hairline-strong hover:border-ink-2 hover:text-ink",
};

export function Button({
  variant = "ghost",
  className,
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant }) {
  return (
    <button
      className={clsx(
        "font-body text-[13px] px-4 py-2 border rounded-sm cursor-pointer transition-all tracking-[-0.005em] disabled:opacity-50 disabled:cursor-not-allowed",
        VARIANT[variant],
        className,
      )}
      {...props}
    />
  );
}
