"use client";

import { useEffect, useRef } from "react";
import { AlertTriangle } from "lucide-react";
import { Button } from "@/components/ui/Button";

interface ConfirmDialogProps {
  open: boolean;
  title: string;
  /** Ne olacağını SOMUT anlat: "3 kayıt silinecek" gibi. */
  description: string;
  confirmLabel?: string;
  cancelLabel?: string;
  /** Geri alınamaz işlemlerde kırmızı buton + uyarı ikonu. */
  destructive?: boolean;
  busy?: boolean;
  onConfirm: () => void;
  onCancel: () => void;
}

/**
 * Geri alınamaz işlemler için onay penceresi.
 *
 * Neden `window.confirm` değil: tarayıcının yerleşik penceresi biçimlendirme
 * kabul etmez, uygulamanın diliyle uyumsuz görünür ve mobil tarayıcılarda
 * bazen hiç çıkmaz. Silme işlemleri geri alınamaz olduğu için onayın
 * güvenilir biçimde görünmesi gerekiyor.
 *
 * Erişilebilirlik: Escape kapatır, açıldığında odak "vazgeç" düğmesine
 * gider (yanlışlıkla Enter'a basan kullanıcı veri silmemeli).
 */
export function ConfirmDialog({
  open,
  title,
  description,
  confirmLabel = "Onayla",
  cancelLabel = "Vazgeç",
  destructive = false,
  busy = false,
  onConfirm,
  onCancel,
}: ConfirmDialogProps) {
  const cancelRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!open) return;
    // Odağı güvenli seçeneğe ver: Enter'a refleksle basan kullanıcı
    // veri silmemeli.
    cancelRef.current?.focus();

    function onKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") onCancel();
    }
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [open, onCancel]);

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="confirm-title"
      onClick={onCancel}
    >
      <div
        className="w-full max-w-sm rounded-2xl border border-border bg-surface p-6"
        // Kartın içine tıklamak pencereyi kapatmamalı.
        onClick={(event) => event.stopPropagation()}
      >
        <div className="flex gap-3">
          {destructive && (
            <AlertTriangle size={20} className="mt-0.5 shrink-0 text-danger" />
          )}
          <div className="min-w-0">
            <h2 id="confirm-title" className="text-base font-semibold">
              {title}
            </h2>
            <p className="mt-1.5 text-sm leading-relaxed text-foreground-muted">
              {description}
            </p>
          </div>
        </div>

        <div className="mt-5 flex justify-end gap-2">
          <Button ref={cancelRef} variant="ghost" onClick={onCancel} disabled={busy}>
            {cancelLabel}
          </Button>
          <Button
            variant={destructive ? "danger" : "primary"}
            onClick={onConfirm}
            loading={busy}
          >
            {confirmLabel}
          </Button>
        </div>
      </div>
    </div>
  );
}
