"use client";

import { motion, type HTMLMotionProps } from "framer-motion";
import type { ReactNode } from "react";

interface ButtonProps extends HTMLMotionProps<"button"> {
  children: ReactNode;
  variant?: "primary" | "secondary";
  loading?: boolean;
}

export function Button({
  children,
  variant = "primary",
  loading,
  className,
  disabled,
  ...props
}: ButtonProps) {
  const base =
    "inline-flex items-center justify-center gap-2 rounded-lg px-5 py-2.5 text-sm font-medium transition-colors disabled:opacity-60 disabled:cursor-not-allowed";
  // Vurgu rengi üzerine BEYAZ metin kullanılmaz: neon zümrüt (#00E3A0)
  // üzerinde beyazın kontrastı yetersiz, metin okunmuyor. Tasarımda bunun
  // için ayrı bir renk var (--on-brand, koyu yeşil-siyah).
  const styles =
    variant === "primary"
      ? "bg-brand text-on-brand font-bold hover:bg-brand-strong"
      : "border border-border-strong text-foreground-secondary hover:border-brand hover:text-foreground";

  return (
    <motion.button
      whileTap={{ scale: 0.98 }}
      className={`${base} ${styles} ${className ?? ""}`}
      disabled={disabled || loading}
      {...props}
    >
      {loading ? "Yükleniyor..." : children}
    </motion.button>
  );
}
