"use client";

import { useEffect, useState, type FormEvent } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { ArrowLeft, Pencil, Plus, Trash2, Wrench } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { Input } from "@/components/ui/Input";
import { Textarea } from "@/components/ui/Textarea";
import { Button } from "@/components/ui/Button";
import { FadeIn, Stagger, StaggerItem } from "@/components/motion/FadeIn";
import { api, ApiError } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import type {
  MaintenanceRecord,
  MaintenanceSummary,
  MaintenanceTypeKey,
} from "@/types";

/** Backend'deki MaintenanceType enum değerleriyle birebir aynı olmalı. */
const TYPE_LABELS: Record<MaintenanceTypeKey, string> = {
  periodic: "Periyodik bakım",
  engine: "Motor",
  transmission: "Şanzıman / debriyaj",
  brakes: "Fren",
  suspension: "Süspansiyon",
  electrical: "Elektrik",
  tires: "Lastik",
  inspection: "Muayene",
  insurance: "Sigorta / kasko",
  other: "Diğer",
};

const emptyForm = {
  type: "periodic" as MaintenanceTypeKey,
  title: "",
  performed_on: new Date().toISOString().slice(0, 10),
  mileage_km: "",
  cost_try: "",
  service_name: "",
  notes: "",
};

function MaintenanceContent() {
  const params = useParams<{ id: string }>();
  const { token } = useAuth();
  const vehicleId = params.id;

  const [records, setRecords] = useState<MaintenanceRecord[]>([]);
  const [summary, setSummary] = useState<MaintenanceSummary | null>(null);
  const [form, setForm] = useState(emptyForm);
  const [showForm, setShowForm] = useState(false);
  // null = yeni kayit, dolu = duzenlenen kaydin kimligi.
  const [editingId, setEditingId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  async function load() {
    if (!token || !vehicleId) return;
    try {
      const [list, stats] = await Promise.all([
        api.listMaintenance(vehicleId, token),
        api.maintenanceSummary(vehicleId, token),
      ]);
      setRecords(list);
      setSummary(stats);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Kayıtlar yüklenemedi.");
    }
  }

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token, vehicleId]);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    if (!token) return;
    if (form.title.trim().length < 2) {
      setError("Başlık gerekli.");
      return;
    }
    setError(null);
    setSaving(true);
    try {
      if (editingId) {
        // Düzenlemede boş bırakılan alanlar `null` gönderilir ki kullanıcı
        // bir tutarı ya da notu gerçekten SİLEBİLSİN. `undefined` "değiştirme"
        // demek olurdu ve temizleme imkânsızlaşırdı.
        await api.updateMaintenance(
          vehicleId,
          editingId,
          {
            type: form.type,
            title: form.title.trim(),
            performed_on: form.performed_on,
            mileage_km: form.mileage_km ? Number(form.mileage_km) : null,
            cost_try: form.cost_try ? Number(form.cost_try.replace(",", ".")) : null,
            service_name: form.service_name.trim() || null,
            notes: form.notes.trim() || null,
          },
          token
        );
      } else {
        await api.createMaintenance(
          vehicleId,
          {
            type: form.type,
            title: form.title.trim(),
            performed_on: form.performed_on,
            mileage_km: form.mileage_km ? Number(form.mileage_km) : undefined,
            cost_try: form.cost_try ? Number(form.cost_try.replace(",", ".")) : undefined,
            service_name: form.service_name.trim() || undefined,
            notes: form.notes.trim() || undefined,
          },
          token
        );
      }
      closeForm();
      await load();
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : editingId
            ? "Kayıt güncellenemedi."
            : "Kayıt eklenemedi."
      );
    } finally {
      setSaving(false);
    }
  }

  function closeForm() {
    setForm(emptyForm);
    setEditingId(null);
    setShowForm(false);
    setError(null);
  }

  /** Kaydı forma yükleyip düzenleme moduna geçer. */
  function startEdit(record: MaintenanceRecord) {
    setForm({
      type: record.type,
      title: record.title,
      performed_on: record.performed_on,
      mileage_km: record.mileage_km?.toString() ?? "",
      cost_try: record.cost_try?.toString() ?? "",
      service_name: record.service_name ?? "",
      notes: record.notes ?? "",
    });
    setEditingId(record.id);
    setShowForm(true);
    setError(null);
  }

  async function remove(record: MaintenanceRecord) {
    if (!token) return;
    setRecords((prev) => prev.filter((r) => r.id !== record.id));
    try {
      await api.deleteMaintenance(vehicleId, record.id, token);
      await load();
    } catch {
      await load();
    }
  }

  return (
    <AppShell title="Bakım geçmişi" subtitle="Yapılan bakımları, değişen parçaları ve masrafları kaydet.">
      <div className="max-w-3xl">
          <FadeIn>
            <Link
              href={`/vehicles/${vehicleId}`}
              className="inline-flex items-center gap-1.5 text-sm text-foreground-muted transition-colors hover:text-foreground"
            >
              <ArrowLeft size={15} />
              Araca dön
            </Link>
          </FadeIn>

          {summary && summary.record_count > 0 && (
            <FadeIn delay={0.08}>
              <div className="card mt-6 grid grid-cols-3 divide-x divide-border py-5">
                <Metric label="Kayıt" value={String(summary.record_count)} />
                <Metric
                  label="Toplam gider"
                  value={`${summary.total_cost_try.toLocaleString("tr-TR")} TL`}
                />
                <Metric
                  label="Son bakım"
                  value={
                    summary.last_performed_on
                      ? new Date(summary.last_performed_on).toLocaleDateString("tr-TR")
                      : "—"
                  }
                />
              </div>
            </FadeIn>
          )}

          <div className="mt-6">
            {showForm ? (
              <FadeIn>
                <form onSubmit={onSubmit} className="card p-6">
                  <h2 className="font-display font-semibold">Bakım kaydı ekle</h2>

                  <div className="mt-4 flex flex-col gap-4">
                    <div className="flex flex-col gap-1.5">
                      <label htmlFor="type" className="text-sm font-medium">
                        Tür
                      </label>
                      <select
                        id="type"
                        value={form.type}
                        onChange={(e) =>
                          setForm({ ...form, type: e.target.value as MaintenanceTypeKey })
                        }
                        className="rounded-lg border border-border bg-surface-sunken px-3.5 py-2.5 text-sm shadow-[inset_0_1px_2px_rgba(0,0,0,0.3)] outline-none transition-all focus:border-brand focus:shadow-[inset_0_1px_2px_rgba(0,0,0,0.3),0_0_0_3px_rgba(0,227,160,0.15)]"
                      >
                        {Object.entries(TYPE_LABELS).map(([key, label]) => (
                          <option key={key} value={key}>
                            {label}
                          </option>
                        ))}
                      </select>
                    </div>

                    <Input
                      label="Başlık"
                      required
                      placeholder="ör. Yağ ve filtre değişimi"
                      value={form.title}
                      onChange={(e) => setForm({ ...form, title: e.target.value })}
                    />

                    <div className="grid gap-4 sm:grid-cols-3">
                      <Input
                        label="Tarih"
                        type="date"
                        required
                        value={form.performed_on}
                        onChange={(e) =>
                          setForm({ ...form, performed_on: e.target.value })
                        }
                      />
                      <Input
                        label="Kilometre"
                        type="number"
                        min={0}
                        placeholder="120000"
                        value={form.mileage_km}
                        onChange={(e) => setForm({ ...form, mileage_km: e.target.value })}
                      />
                      <Input
                        label="Tutar (TL)"
                        type="number"
                        min={0}
                        step="0.01"
                        placeholder="3500"
                        value={form.cost_try}
                        onChange={(e) => setForm({ ...form, cost_try: e.target.value })}
                      />
                    </div>

                    <Input
                      label="Servis (opsiyonel)"
                      placeholder="ör. Yetkili servis / Ahmet Usta"
                      value={form.service_name}
                      onChange={(e) => setForm({ ...form, service_name: e.target.value })}
                    />

                    <Textarea
                      label="Not (opsiyonel)"
                      maxLength={2000}
                      placeholder="Değişen parçalar, gözlemler..."
                      value={form.notes}
                      onChange={(e) => setForm({ ...form, notes: e.target.value })}
                    />
                  </div>

                  {error && <p className="mt-4 text-sm text-danger">{error}</p>}

                  <div className="mt-5 flex gap-3">
                    <Button type="submit" loading={saving} className="flex-1">
                      {editingId ? "Değişiklikleri kaydet" : "Kaydet"}
                    </Button>
                    <Button type="button" variant="secondary" onClick={closeForm}>
                      Vazgeç
                    </Button>
                  </div>
                </form>
              </FadeIn>
            ) : (
              <Button
                onClick={() => {
                  // Önce düzenleme yapılmışsa form dolu kalırdı; temiz aç.
                  setForm(emptyForm);
                  setEditingId(null);
                  setShowForm(true);
                }}
                className="w-full"
              >
                <Plus size={16} />
                Kayıt ekle
              </Button>
            )}
          </div>

          <section className="mt-8">
            {records.length === 0 ? (
              <div className="rounded-2xl border border-dashed border-border-strong bg-surface/30 py-14 text-center">
                <Wrench size={22} className="mx-auto text-foreground-muted" />
                <p className="mt-3 font-display font-semibold">Henüz bakım kaydı yok</p>
                <p className="mx-auto mt-1 max-w-sm text-sm leading-relaxed text-foreground-muted">
                  İlk kaydını ekleyerek aracının bakım geçmişini tutmaya başla.
                </p>
              </div>
            ) : (
              <Stagger className="flex flex-col gap-3">
                {records.map((record) => (
                  <StaggerItem key={record.id}>
                    <RecordCard
                      record={record}
                      onEdit={() => startEdit(record)}
                      onDelete={() => remove(record)}
                    />
                  </StaggerItem>
                ))}
              </Stagger>
            )}
          </section>
        </div>
    </AppShell>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="px-4 text-center">
      <p className="font-display truncate text-base font-bold tabular-nums">{value}</p>
      <p className="mt-0.5 text-xs text-foreground-muted">{label}</p>
    </div>
  );
}

function RecordCard({
  record,
  onEdit,
  onDelete,
}: {
  record: MaintenanceRecord;
  onEdit: () => void;
  onDelete: () => void;
}) {
  return (
    <div className="rounded-xl border border-border bg-surface p-4 shadow-sm transition-shadow hover:shadow-md">
      <div className="flex items-start justify-between gap-3">
        <p className="text-sm font-medium">{record.title}</p>
        <div className="flex shrink-0 items-center gap-3">
          {record.cost_try != null && (
            <span className="text-sm font-bold tabular-nums">
              {record.cost_try.toLocaleString("tr-TR")} TL
            </span>
          )}
          <button
            type="button"
            onClick={onEdit}
            aria-label="Kaydı düzenle"
            className="rounded-md p-1 text-foreground-muted transition-colors hover:bg-brand/10 hover:text-brand"
          >
            <Pencil size={15} />
          </button>
          <button
            type="button"
            onClick={onDelete}
            aria-label="Kaydı sil"
            className="rounded-md p-1 text-foreground-muted transition-colors hover:bg-danger/10 hover:text-danger"
          >
            <Trash2 size={15} />
          </button>
        </div>
      </div>

      <div className="mt-2 flex flex-wrap items-center gap-3">
        <span className="rounded-full bg-brand/10 px-2 py-0.5 text-xs font-semibold text-brand">
          {TYPE_LABELS[record.type] ?? record.type}
        </span>
        <span className="text-xs text-foreground-muted">
          {[
            new Date(record.performed_on).toLocaleDateString("tr-TR"),
            record.mileage_km ? `${record.mileage_km.toLocaleString("tr-TR")} km` : null,
          ]
            .filter(Boolean)
            .join(" · ")}
        </span>
      </div>

      {(record.service_name || record.notes) && (
        <div className="mt-2 text-xs leading-relaxed text-foreground-muted">
          {record.service_name && <p>{record.service_name}</p>}
          {record.notes && <p>{record.notes}</p>}
        </div>
      )}
    </div>
  );
}

export default function MaintenancePage() {
  return <MaintenanceContent />;
}
