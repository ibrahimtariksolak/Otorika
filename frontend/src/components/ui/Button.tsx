"use client";

import { motion, type HTMLMotionProps } from "framer-motion";
import { forwardRef, type ReactNode } from "react";

interface ButtonProps extends HTMLMotionProps<"button"> {
  children: ReactNode;
  variant?: "primary" | "secondary" | "ghost" | "danger";
  loading?: boolean;
}

const BASE =
  "inline-flex items-center justify-center gap-2 rounded-lg px-5 py-2.5 text-sm font-medium transition-colors disabled:opacity-60 disabled:cursor-not-allowed";

const VARIANTS: Record<NonNullable<ButtonProps["variant"]>, string> = {
  // Vurgu rengi üzerine BEYAZ metin kullanılmaz: neon zümrüt (#00E3A0)
  // üzerinde beyazın kontrastı yetersiz, metin okunmuyor. Tasarımda bunun
  // için ayrı bir renk var (--on-brand, koyu yeşil-siyah).
  primary: "bg-brand text-on-brand font-bold hover:bg-brand-strong",
  secondary:
    "border border-border-strong text-foreground-secondary hover:border-brand hover:text-foreground",
  // Onay penceresinde "vazgeç" için: görünür ama dikkat çekmeyen seçenek.
  ghost: "text-foreground-muted hover:bg-surface-muted hover:text-foreground",
  // Geri alınamaz işlemler için. Kırmızı zeminde beyaz kontrastı yeterli.
  danger: "bg-danger text-white font-semibold hover:opacity-90",
};

/**
 * `forwardRef` gerekli: onay penceresi açıldığında odağı "vazgeç"
 * düğmesine taşıyor -- yanlışlıkla Enter'a basan kullanıcı veri silmemeli.
 */
export const Button = forwardRef<HTMLButtonElement, ButtonProps>(function Button(
  { children, variant = "primary", loading, className, disabled, ...props },
  ref
) {
  return (
    <motion.button
      ref={ref}
      whileTap={{ scale: 0.98 }}
      className={`${BASE} ${VARIANTS[variant]} ${className ?? ""}`}
      disabled={disabled || loading}
      {...props}
    >
      {loading ? "Yükleniyor..." : children}
    </motion.button>
  );
});
