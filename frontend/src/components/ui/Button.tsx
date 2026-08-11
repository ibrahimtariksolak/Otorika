"use client";

import { motion, type HTMLMotionProps } from "framer-motion";
import { forwardRef, type ReactNode } from "react";

interface ButtonProps extends HTMLMotionProps<"button"> {
  children: ReactNode;
  variant?: "primary" | "secondary" | "ghost" | "danger";
  loading?: boolean;
}

const BASE =
  "inline-flex items-center justify-center gap-2 rounded-lg px-5 py-2.5 text-sm font-medium transition-all duration-200 disabled:opacity-60 disabled:cursor-not-allowed disabled:shadow-none";

const VARIANTS: Record<NonNullable<ButtonProps["variant"]>, string> = {
  // Vurgu rengi üzerine BEYAZ metin kullanılmaz: neon zümrüt (#00E3A0)
  // üzerinde beyazın kontrastı yetersiz, metin okunmuyor. Tasarımda bunun
  // için ayrı bir renk var (--on-brand, koyu yeşil-siyah).
  // Degrade + glow: düz dolgu butonu çevresindeki koyu zeminden yeterince
  // ayrışmıyordu; marka rengi zaten "kendinden ışıklı" tasarlanmış, buton
  // da o ışığı çevresine taşımalı.
  primary:
    "bg-gradient-to-b from-brand-strong to-brand text-on-brand font-bold shadow-glow hover:shadow-glow-lg hover:from-brand-strong hover:to-brand-strong",
  secondary:
    "border border-border-strong bg-surface/60 text-foreground-secondary shadow-sm hover:border-brand hover:text-foreground hover:bg-surface",
  // Onay penceresinde "vazgeç" için: görünür ama dikkat çekmeyen seçenek.
  ghost: "text-foreground-muted hover:bg-surface-muted hover:text-foreground",
  // Geri alınamaz işlemler için. Kırmızı zeminde beyaz kontrastı yeterli.
  danger: "bg-danger text-white font-semibold shadow-sm hover:opacity-90",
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
