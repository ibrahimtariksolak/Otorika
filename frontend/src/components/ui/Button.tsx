import { forwardRef, type ButtonHTMLAttributes, type ReactNode } from "react";

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  children: ReactNode;
  variant?: "primary" | "secondary" | "ghost" | "danger";
  loading?: boolean;
}

const BASE =
  "inline-flex items-center justify-center gap-2 rounded-lg px-4 py-2 text-[15px] font-semibold transition-colors disabled:cursor-not-allowed disabled:opacity-50";

const VARIANTS: Record<NonNullable<ButtonProps["variant"]>, string> = {
  // Birincil eylem: kehribar dolgu, SİYAH etiket (beyaz kehribarda
  // okunmuyor), 1px koyu kehribar çerçeve -- PostHog ölçüleri.
  primary: "border border-primary-edge bg-primary text-on-primary hover:bg-primary-hover",
  // İkincil: dolgusuz, 1px siyah çerçeve.
  secondary: "border border-ink bg-transparent text-foreground-secondary hover:bg-surface-sunken",
  // Onay penceresinde "vazgeç" için: görünür ama dikkat çekmeyen seçenek.
  ghost: "text-foreground-muted hover:bg-surface-sunken hover:text-foreground",
  // Geri alınamaz işlemler için.
  danger: "bg-danger text-white hover:bg-danger/90",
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
    <button
      ref={ref}
      className={`${BASE} ${VARIANTS[variant]} ${className ?? ""}`}
      disabled={disabled || loading}
      {...props}
    >
      {loading ? "Yükleniyor…" : children}
    </button>
  );
});
