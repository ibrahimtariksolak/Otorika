"use client";

import { useEffect, useState, type FormEvent } from "react";
import { CheckCircle2, Clock, ShieldQuestion, XCircle } from "lucide-react";
import { AuthGuard } from "@/components/AuthGuard";
import { DashboardNav } from "@/components/DashboardNav";
import { useAuth } from "@/lib/auth-context";
import { api, ApiError } from "@/lib/api";
import { Input } from "@/components/ui/Input";
import { Textarea } from "@/components/ui/Textarea";
import { Autocomplete } from "@/components/ui/Autocomplete";
import { Button } from "@/components/ui/Button";
import {
  ALL_ENGINE_CODES,
  ALL_MODELS,
  CAR_BRANDS,
  CAR_MODELS,
  ENGINE_CODES,
} from "@/lib/car-data";
import { FadeIn, Stagger, StaggerItem } from "@/components/motion/FadeIn";
import type { IssueReport } from "@/types";

const MIN_DESCRIPTION = 20;

const emptyForm = {
  brand: "",
  model: "",
  engine_code: "",
  year: "",
  mileage_km: "",
  title: "",
  description: "",
};

function statusOf(report: IssueReport) {
  if (!report.is_moderated) {
    return {
      label: "İnceleniyor",
      icon: Clock,
      className: "bg-accent/10 text-accent",
      hint: "Bildirimin moderasyon sırasında.",
    };
  }
  if (report.is_approved) {
    return {
      label: "Onaylandı",
      icon: CheckCircle2,
      className: "bg-success/10 text-success",
      hint: "Kronik arıza veritabanına eklendi. Teşekkürler!",
    };
  }
  return {
    label: "Onaylanmadı",
    icon: XCircle,
    className: "bg-danger/10 text-danger",
    hint: "Bu bildirim veritabanına eklenmedi.",
  };
}

function ReportIssueContent() {
  const { token } = useAuth();
  const [form, setForm] = useState(emptyForm);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);
  const [loading, setLoading] = useState(false);
  const [reports, setReports] = useState<IssueReport[]>([]);

  useEffect(() => {
    if (!token) return;
    api.listMyIssueReports(token).then(setReports).catch(() => null);
  }, [token]);

  const descriptionTooShort =
    form.description.length > 0 && form.description.trim().length < MIN_DESCRIPTION;

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    if (!token) return;
    setError(null);
    setSuccess(false);

    if (form.description.trim().length < MIN_DESCRIPTION) {
      setError(`Arıza tarifi en az ${MIN_DESCRIPTION} karakter olmalı.`);
      return;
    }

    setLoading(true);
    try {
      const created = await api.createIssueReport(
        {
          brand: form.brand.trim(),
          model: form.model.trim(),
          engine_code: form.engine_code.trim() || undefined,
          year: form.year ? Number(form.year) : undefined,
          mileage_km: form.mileage_km ? Number(form.mileage_km) : undefined,
          title: form.title.trim() || undefined,
          description: form.description.trim(),
        },
        token
      );
      setReports((prev) => [created, ...prev]);
      setForm(emptyForm);
      setSuccess(true);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Bildirim gönderilemedi.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      <DashboardNav />
      <main className="flex-1">
        <div className="mx-auto max-w-2xl px-6 py-12">
          <FadeIn>
            <h1 className="text-2xl font-semibold tracking-tight">Arıza bildir</h1>
            <p className="mt-1.5 text-sm text-foreground-muted leading-relaxed">
              Aracında yaşadığın kronik bir arızayı paylaş. Bildirimler moderasyondan
              geçtikten sonra kronik arıza veritabanına eklenir ve diğer sürücülerin
              teşhislerinde kullanılır.
            </p>
          </FadeIn>

          <FadeIn delay={0.08}>
            <div className="mt-6 flex gap-3 rounded-xl border border-border bg-surface p-4">
              <ShieldQuestion size={18} className="mt-0.5 shrink-0 text-foreground-muted" />
              <p className="text-sm text-foreground-muted leading-relaxed">
                Doğrulanmamış bildirimler arama sonuçlarında görünmez. Bu, veritabanının
                güvenilir kalması için bilinçli bir tercih — teşhis motoruna yalnızca
                doğrulanmış kayıtlar bağlam olarak verilir.
              </p>
            </div>
          </FadeIn>

          <FadeIn delay={0.16}>
            <form onSubmit={onSubmit} className="mt-8 flex flex-col gap-4">
              <div className="grid gap-4 sm:grid-cols-2">
                <Autocomplete
                  label="Marka"
                  required
                  placeholder="Marka giriniz"
                  suggestions={CAR_BRANDS}
                  value={form.brand}
                  onChange={(v) => setForm({ ...form, brand: v })}
                />
                <Autocomplete
                  label="Model"
                  required
                  placeholder="Model giriniz"
                  suggestions={CAR_MODELS[form.brand] ?? ALL_MODELS}
                  value={form.model}
                  onChange={(v) => setForm({ ...form, model: v })}
                />
              </div>

              <Autocomplete
                label="Motor kodu (opsiyonel)"
                placeholder="Motor kodu giriniz"
                suggestions={ENGINE_CODES[form.brand] ?? ALL_ENGINE_CODES}
                value={form.engine_code}
                onChange={(v) => setForm({ ...form, engine_code: v })}
              />

              <div className="grid gap-4 sm:grid-cols-2">
                <Input
                  label="Model yılı (opsiyonel)"
                  type="number"
                  min={1950}
                  max={2100}
                  placeholder="2018"
                  value={form.year}
                  onChange={(e) => setForm({ ...form, year: e.target.value })}
                />
                <Input
                  label="Kilometre (opsiyonel)"
                  type="number"
                  min={0}
                  placeholder="120000"
                  value={form.mileage_km}
                  onChange={(e) => setForm({ ...form, mileage_km: e.target.value })}
                />
              </div>

              <Input
                label="Kısa başlık (opsiyonel)"
                maxLength={255}
                placeholder="ör. Zincir gerdirici sesi"
                value={form.title}
                onChange={(e) => setForm({ ...form, title: e.target.value })}
              />

              <Textarea
                label="Arıza tarifi"
                required
                showCount
                maxLength={5000}
                placeholder="Belirtiyi, ne zaman/nasıl ortaya çıktığını ve varsa serviste yapılan işlemi olabildiğince ayrıntılı yaz."
                value={form.description}
                onChange={(e) => setForm({ ...form, description: e.target.value })}
                error={
                  descriptionTooShort
                    ? `En az ${MIN_DESCRIPTION} karakter gerekli.`
                    : undefined
                }
              />

              {error && <p className="text-sm text-danger">{error}</p>}
              {success && (
                <p className="flex items-center gap-2 text-sm text-success">
                  <CheckCircle2 size={15} />
                  Bildirimin alındı, moderasyon sırasına eklendi.
                </p>
              )}

              <Button type="submit" loading={loading} className="mt-2 w-full">
                Bildirimi gönder
              </Button>
            </form>
          </FadeIn>

          <section className="mt-12">
            <h2 className="font-medium">Bildirimlerim</h2>
            {reports.length === 0 ? (
              <p className="mt-3 text-sm text-foreground-muted">
                Henüz bir bildirim göndermedin.
              </p>
            ) : (
              <Stagger className="mt-4 flex flex-col gap-3">
                {reports.map((report) => {
                  const status = statusOf(report);
                  return (
                    <StaggerItem key={report.id}>
                      <div className="rounded-xl border border-border bg-surface p-4">
                        <div className="flex items-start justify-between gap-4">
                          <div className="min-w-0">
                            <p className="text-sm font-medium">
                              {report.brand} {report.model}
                              {report.engine_code ? ` · ${report.engine_code}` : ""}
                              {report.year ? ` · ${report.year}` : ""}
                            </p>
                            {report.title && (
                              <p className="mt-0.5 text-sm text-foreground-muted">
                                {report.title}
                              </p>
                            )}
                          </div>
                          <span
                            className={`inline-flex shrink-0 items-center gap-1 rounded-full px-2 py-1 text-xs font-medium ${status.className}`}
                          >
                            <status.icon size={12} />
                            {status.label}
                          </span>
                        </div>
                        <p className="mt-2 line-clamp-2 text-sm text-foreground-muted">
                          {report.description}
                        </p>
                        <p className="mt-2 text-xs text-foreground-muted">{status.hint}</p>
                      </div>
                    </StaggerItem>
                  );
                })}
              </Stagger>
            )}
          </section>
        </div>
      </main>
    </>
  );
}

export default function ReportIssuePage() {
  return (
    <AuthGuard>
      <ReportIssueContent />
    </AuthGuard>
  );
}
