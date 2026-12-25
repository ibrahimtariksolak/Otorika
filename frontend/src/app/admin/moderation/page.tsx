"use client";

import { useCallback, useEffect, useState } from "react";
import { Check, Inbox, X } from "lucide-react";
import { Input } from "@/components/ui/Input";
import { Textarea } from "@/components/ui/Textarea";
import { Button } from "@/components/ui/Button";
import { api, ApiError } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import type { ModerationQueueItem } from "@/types";

type StatusFilter = "pending" | "approved" | "rejected" | "all";

const FILTERS: { key: StatusFilter; label: string }[] = [
  { key: "pending", label: "Bekleyen" },
  { key: "approved", label: "Onaylanan" },
  { key: "rejected", label: "Reddedilen" },
  { key: "all", label: "Tümü" },
];

export default function ModerationPage() {
  const { token } = useAuth();
  const [filter, setFilter] = useState<StatusFilter>("pending");
  const [reports, setReports] = useState<ModerationQueueItem[]>([]);
  const [activeId, setActiveId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    if (!token) return;
    setLoading(true);
    try {
      setReports(await api.adminListReports(filter, token));
      setError(null);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Bildirimler yüklenemedi.");
    } finally {
      setLoading(false);
    }
  }, [token, filter]);

  useEffect(() => {
    // Veri çekme: load() isteğe başlarken yükleniyor durumunu senkron
    // set ediyor; kural bunu kademeli render sanıyor. Dış sistem (API)
    // ile eşitleme, kuralın kapsamadığı meşru kullanım.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    load();
  }, [load]);

  return (
    <main className="flex-1">
      <div className="mx-auto max-w-5xl px-6 py-10">
        <div>
          <h1 className="font-display text-2xl font-semibold tracking-tight">Moderasyon</h1>
          <p className="mt-1.5 text-sm leading-relaxed text-foreground-muted">
            Kullanıcı bildirimlerini incele. Onayladığın bildirim, düzenlediğin
            haliyle kronik arıza veritabanına eklenir ve anında aramalarda çıkar.
          </p>
        </div>

        <div className="mt-6 flex w-fit gap-1 rounded-md bg-surface-muted p-1">
          {FILTERS.map((f) => (
            <button
              key={f.key}
              type="button"
              onClick={() => {
                setFilter(f.key);
                setActiveId(null);
              }}
              className={`rounded-md px-3 py-1.5 text-xs font-medium transition-colors ${
                filter === f.key
                  ? "bg-surface text-foreground"
                  : "text-foreground-muted hover:text-foreground"
              }`}
            >
              {f.label}
            </button>
          ))}
        </div>

        {error && <p className="mt-6 text-sm text-danger">{error}</p>}

        <div className="mt-5 flex flex-col gap-3">
          {loading ? (
            <div className="flex justify-center py-16">
              <div className="h-6 w-6 animate-spin rounded-full border-2 border-border border-t-brand" />
            </div>
          ) : reports.length === 0 ? (
            <div className="rounded-md border border-dashed border-border-strong bg-surface/30 py-16 text-center">
              <Inbox size={22} className="mx-auto text-foreground-muted" />
              <p className="mt-3 font-display font-semibold">
                {filter === "pending"
                  ? "Bekleyen bildirim yok"
                  : "Bu filtrede kayıt yok"}
              </p>
              {filter === "pending" && (
                <p className="mt-1 text-sm text-foreground-muted">
                  Kuyruk temiz.
                </p>
              )}
            </div>
          ) : (
            reports.map((report) => (
              <ReportCard
                key={report.id}
                report={report}
                expanded={activeId === report.id}
                onToggle={() =>
                  setActiveId((prev) => (prev === report.id ? null : report.id))
                }
                onDone={() => {
                  setActiveId(null);
                  load();
                }}
              />
            ))
          )}
        </div>
      </div>
    </main>
  );
}

function ReportCard({
  report,
  expanded,
  onToggle,
  onDone,
}: {
  report: ModerationQueueItem;
  expanded: boolean;
  onToggle: () => void;
  onDone: () => void;
}) {
  const { token } = useAuth();
  const [form, setForm] = useState({
    title: report.title ?? "",
    symptom: report.description,
    probable_cause: "",
    engine_code: report.engine_code ?? "",
    year_from: report.year?.toString() ?? "",
    year_to: report.year?.toString() ?? "",
    estimated_cost_min_try: "",
    estimated_cost_max_try: "",
    confidence: "low" as "low" | "medium" | "high",
    moderator_note: "",
  });
  const [rejectNote, setRejectNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const status = !report.is_moderated
    ? { label: "Bekliyor", className: "bg-accent/10 text-accent" }
    : report.is_approved
      ? { label: "Onaylandı", className: "bg-success/10 text-success" }
      : { label: "Reddedildi", className: "bg-danger/10 text-danger" };

  async function approve() {
    if (!token) return;
    if (form.title.trim().length < 3 || form.probable_cause.trim().length < 10) {
      setError("Başlık ve olası neden alanları doldurulmalı.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await api.adminApproveReport(
        report.id,
        {
          title: form.title.trim(),
          symptom: form.symptom.trim(),
          probable_cause: form.probable_cause.trim(),
          engine_code: form.engine_code.trim() || undefined,
          year_from: form.year_from ? Number(form.year_from) : undefined,
          year_to: form.year_to ? Number(form.year_to) : undefined,
          estimated_cost_min_try: form.estimated_cost_min_try
            ? Number(form.estimated_cost_min_try)
            : undefined,
          estimated_cost_max_try: form.estimated_cost_max_try
            ? Number(form.estimated_cost_max_try)
            : undefined,
          confidence: form.confidence,
          moderator_note: form.moderator_note.trim() || undefined,
        },
        token
      );
      onDone();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Onaylanamadı.");
    } finally {
      setBusy(false);
    }
  }

  async function reject() {
    if (!token) return;
    if (rejectNote.trim().length < 3) {
      setError("Ret gerekçesi zorunlu.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await api.adminRejectReport(report.id, rejectNote.trim(), token);
      onDone();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Reddedilemedi.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="card overflow-hidden">
      <button
        type="button"
        onClick={onToggle}
        className="flex w-full items-start justify-between gap-4 p-5 text-left"
      >
        <div className="min-w-0">
          <p className="text-sm font-medium">
            {report.brand} {report.model}
            {report.engine_code ? ` · ${report.engine_code}` : ""}
            {report.year ? ` · ${report.year}` : ""}
          </p>
          {report.title && (
            <p className="mt-0.5 text-sm text-foreground-muted">{report.title}</p>
          )}
          <p className="mt-1.5 line-clamp-2 text-sm leading-relaxed text-foreground-muted">
            {report.description}
          </p>
          <p className="mt-2 text-xs text-foreground-muted">
            {report.reporter_email} ·{" "}
            {new Date(report.created_at).toLocaleDateString("tr-TR")}
          </p>
        </div>
        <span
          className={`shrink-0 rounded-full px-2.5 py-1 text-xs font-semibold ${status.className}`}
        >
          {status.label}
        </span>
      </button>

      {expanded && !report.is_moderated && (
        <div className="border-t border-border p-5">
          {/* Kullanıcının ham metni olduğu gibi yayınlanmaz: moderatör
              yayınlanabilir hale getirir. Veritabanının kalite iddiasının
              pratikteki karşılığı bu adım. */}
          <p className="text-sm font-medium">Kronik arıza kaydına dönüştür</p>
          <p className="mt-1 text-xs leading-relaxed text-foreground-muted">
            Kullanıcının metnini yayınlanabilir hale getir. Onaylandığında bu
            bilgilerle yeni bir kronik arıza kaydı oluşturulur.
          </p>

          <div className="mt-4 flex flex-col gap-4">
            <Input
              label="Başlık"
              value={form.title}
              onChange={(e) => setForm({ ...form, title: e.target.value })}
              placeholder="ör. Zincir gerdirici sesi"
            />
            <Textarea
              label="Belirti"
              value={form.symptom}
              onChange={(e) => setForm({ ...form, symptom: e.target.value })}
            />
            <Textarea
              label="Olası neden"
              value={form.probable_cause}
              onChange={(e) => setForm({ ...form, probable_cause: e.target.value })}
              placeholder="Teknik açıklama — kullanıcının metninden çıkarılabilenler"
            />

            <div className="grid gap-4 sm:grid-cols-3">
              <Input
                label="Motor kodu"
                value={form.engine_code}
                onChange={(e) => setForm({ ...form, engine_code: e.target.value })}
              />
              <Input
                label="Yıl (baş)"
                type="number"
                value={form.year_from}
                onChange={(e) => setForm({ ...form, year_from: e.target.value })}
              />
              <Input
                label="Yıl (son)"
                type="number"
                value={form.year_to}
                onChange={(e) => setForm({ ...form, year_to: e.target.value })}
              />
            </div>

            <div className="grid gap-4 sm:grid-cols-3">
              <Input
                label="Maliyet alt (TL)"
                type="number"
                value={form.estimated_cost_min_try}
                onChange={(e) =>
                  setForm({ ...form, estimated_cost_min_try: e.target.value })
                }
              />
              <Input
                label="Maliyet üst (TL)"
                type="number"
                value={form.estimated_cost_max_try}
                onChange={(e) =>
                  setForm({ ...form, estimated_cost_max_try: e.target.value })
                }
              />
              <div className="flex flex-col gap-1.5">
                <label htmlFor={`conf-${report.id}`} className="text-sm font-medium">
                  Güven
                </label>
                <select
                  id={`conf-${report.id}`}
                  value={form.confidence}
                  onChange={(e) =>
                    setForm({
                      ...form,
                      confidence: e.target.value as "low" | "medium" | "high",
                    })
                  }
                  className="rounded border border-border-strong bg-surface px-3 py-2 text-sm outline-none transition-colors focus:border-ink"
                >
                  <option value="low">Düşük</option>
                  <option value="medium">Orta</option>
                  <option value="high">Yüksek</option>
                </select>
              </div>
            </div>
          </div>

          {error && <p className="mt-4 text-sm text-danger">{error}</p>}

          <Button onClick={approve} loading={busy} className="mt-5">
            <Check size={16} />
            Onayla ve yayınla
          </Button>

          <div className="mt-6 border-t border-border pt-5">
            <Input
              label="Ret gerekçesi"
              value={rejectNote}
              onChange={(e) => setRejectNote(e.target.value)}
              placeholder="Neden reddedildiği — kayıt altına alınır"
            />
            <Button variant="secondary" onClick={reject} loading={busy} className="mt-3">
              <X size={16} />
              Reddet
            </Button>
          </div>
        </div>
      )}

      {expanded && report.is_moderated && (
        <div className="border-t border-border p-5 text-sm text-foreground-muted">
          {report.moderated_at && (
            <p>
              {new Date(report.moderated_at).toLocaleString("tr-TR")} tarihinde
              sonuçlandırıldı.
            </p>
          )}
          {report.moderator_note && (
            <p className="mt-1.5">Moderatör notu: {report.moderator_note}</p>
          )}
        </div>
      )}
    </div>
  );
}
