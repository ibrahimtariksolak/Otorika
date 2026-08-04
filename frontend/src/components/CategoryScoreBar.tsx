"use client";

import { motion } from "framer-motion";

interface CategoryScoreBarProps {
  label: string;
  /** 0-100. Yüksek = iyi (bu sistemde bilinen kronik arıza kaydı yok). */
  score: number;
  issueCount: number;
}

/**
 * Sistem bazlı risk çubuğu (motor 58, şanzıman 74, elektrik 100...).
 *
 * Renk eşikleri ScoreRing ile aynı tutuldu (70 ve 40) ki kullanıcı iki
 * bileşeni aynı şekilde okuyabilsin.
 */
export function CategoryScoreBar({ label, score, issueCount }: CategoryScoreBarProps) {
  const clamped = Math.min(100, Math.max(0, score));
  const color =
    clamped >= 70 ? "var(--success)" : clamped >= 40 ? "var(--accent)" : "var(--danger)";

  return (
    <div className="mb-3.5">
      <div className="flex items-baseline gap-3">
        <span className="flex-1 text-sm font-medium">{label}</span>
        <span className="text-xs text-foreground-muted">
          {issueCount === 0 ? "kayıt yok" : `${issueCount} kayıt`}
        </span>
        <span className="text-sm font-bold tabular-nums" style={{ color }}>
          {clamped}
        </span>
      </div>
      <div className="mt-1.5 h-[7px] w-full overflow-hidden rounded-full bg-border">
        <motion.div
          className="h-full rounded-full"
          style={{ backgroundColor: color }}
          initial={{ width: 0 }}
          animate={{ width: `${clamped}%` }}
          transition={{ duration: 0.65, ease: "easeOut" }}
        />
      </div>
    </div>
  );
}
