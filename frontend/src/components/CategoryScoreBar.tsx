"use client";

import { motion } from "framer-motion";

interface CategoryScoreBarProps {
  label: string;
  /**
   * 0-100. Yüksek = iyi. `null` ise veritabanında bu sisteme ait KAYIT YOK
   * — bu, "sorun yok" anlamına gelmez ve dolu yeşil çubuk olarak
   * gösterilmemelidir.
   */
  score: number | null;
  issueCount: number;
}

export function CategoryScoreBar({ label, score, issueCount }: CategoryScoreBarProps) {
  // Kayıt yoksa nötr göster: kesikli boş çubuk + "kayıt yok" etiketi.
  // Veri eksikliğini aracın lehine yorumlamak yanıltıcı olurdu.
  if (score === null) {
    return (
      <div className="mb-3.5">
        <div className="flex items-baseline gap-3">
          <span className="flex-1 text-sm font-medium text-foreground-muted">{label}</span>
          <span className="text-xs text-foreground-dim">veritabanında kayıt yok</span>
        </div>
        <div className="mt-1.5 h-[7px] w-full rounded-full border border-dashed border-border-strong" />
      </div>
    );
  }

  const clamped = Math.min(100, Math.max(0, score));
  const color =
    clamped >= 70 ? "var(--success)" : clamped >= 40 ? "var(--accent)" : "var(--danger)";

  return (
    <div className="mb-3.5">
      <div className="flex items-baseline gap-3">
        <span className="flex-1 text-sm font-medium">{label}</span>
        <span className="text-xs text-foreground-muted">{issueCount} kayıt</span>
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
