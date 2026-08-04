"use client";

import { useState } from "react";
import { CheckCircle2, MinusCircle } from "lucide-react";
import { api, ApiError } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import type { ConfirmationStats } from "@/types";

interface ConfirmationBarProps {
  issueId: string;
  /**
   * Kaydın kaynak doğrulama sayısı (NHTSA şikayet sayısı vb.). Kullanıcı
   * oylarından AYRI gösterilir — ikisini tek sayaca karıştırmak "bu sayı
   * nereden geliyor" sorusunu cevaplanamaz hale getirirdi.
   */
  sourceVerificationCount?: number;
}

/**
 * Kronik arıza kartlarının altına eklenen "ben de yaşadım / yaşamadım" şeridi.
 *
 * Neden bu akış: veritabanının soğuk başlangıç problemi var. Boş bir forma
 * arıza metni yazdırmak yüksek sürtünmeli bir istektir; mevcut bir kayda tek
 * tıkla oy vermek düşük. Topluluk katmanının ilk adımı bu yüzden serbest
 * metin değil, bu buton.
 *
 * Oy sayıları ilk açılışta YÜKLENMEZ — 20 kartlık bir listede 20 ekstra
 * istek demekti. Kullanıcı etkileşime girdiğinde yüklenir.
 */
export function ConfirmationBar({
  issueId,
  sourceVerificationCount = 0,
}: ConfirmationBarProps) {
  const { token } = useAuth();
  const [stats, setStats] = useState<ConfirmationStats | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function vote(next: "experienced" | "not_experienced") {
    if (!token) {
      setError("Oy vermek için giriş yapman gerekiyor.");
      return;
    }
    if (busy) return;
    setBusy(true);
    setError(null);
    try {
      // Aynı oya tekrar tıklamak oyu geri çeker — kullanıcı fikrini
      // değiştirdiğinde ya da yanlışlıkla tıkladığında çıkış yolu olmalı.
      if (stats?.my_vote === next) {
        await api.removeConfirmation(issueId, token);
        setStats(await api.confirmationStats(issueId, token));
      } else {
        setStats(await api.setConfirmation(issueId, next, token));
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Oy kaydedilemedi.");
    } finally {
      setBusy(false);
    }
  }

  const myVote = stats?.my_vote ?? null;

  return (
    <div className="mt-3 border-t border-border pt-3">
      <div className="flex items-baseline justify-between gap-3">
        <span className="text-xs text-foreground-muted">Bu aracı kullandın mı?</span>
        {sourceVerificationCount > 0 && (
          <span className="text-xs text-foreground-muted">
            {sourceVerificationCount} kaynak bildirimi
          </span>
        )}
      </div>

      <div className="mt-2 flex gap-2">
        <VoteButton
          icon={CheckCircle2}
          label="Ben de yaşadım"
          count={stats?.experienced_count}
          selected={myVote === "experienced"}
          tone="danger"
          disabled={busy}
          onClick={() => vote("experienced")}
        />
        <VoteButton
          icon={MinusCircle}
          label="Yaşamadım"
          count={stats?.not_experienced_count}
          selected={myVote === "not_experienced"}
          tone="success"
          disabled={busy}
          onClick={() => vote("not_experienced")}
        />
      </div>

      {error && <p className="mt-2 text-xs text-danger">{error}</p>}
    </div>
  );
}

interface VoteButtonProps {
  icon: React.ComponentType<{ size?: number }>;
  label: string;
  /** undefined = sayılar henüz yüklenmedi (kullanıcı hiç tıklamadı). */
  count?: number;
  selected: boolean;
  tone: "danger" | "success";
  disabled: boolean;
  onClick: () => void;
}

function VoteButton({
  icon: Icon,
  label,
  count,
  selected,
  tone,
  disabled,
  onClick,
}: VoteButtonProps) {
  const selectedClass =
    tone === "danger" ? "bg-danger/10 text-danger" : "bg-success/10 text-success";

  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled}
      className={`flex flex-1 items-center justify-center gap-1.5 rounded-lg px-3 py-2 text-xs font-medium transition-colors disabled:opacity-60 ${
        selected
          ? selectedClass
          : "bg-surface-muted text-foreground-muted hover:text-foreground"
      }`}
    >
      <Icon size={14} />
      <span className="truncate">{label}</span>
      {count !== undefined && count > 0 && (
        <span className="font-bold tabular-nums">{count}</span>
      )}
    </button>
  );
}
