"use client";

import { useEffect, useState, type FormEvent } from "react";
import {
  AlertTriangle,
  CheckSquare,
  ClipboardList,
  Gauge,
  HelpCircle,
  Info,
  ShieldCheck,
  Trash2,
} from "lucide-react";
import { Navbar } from "@/components/Navbar";
import { Footer } from "@/components/Footer";
import { Input } from "@/components/ui/Input";
import { Button } from "@/components/ui/Button";
import { Autocomplete } from "@/components/ui/Autocomplete";
import { CategoryScoreBar } from "@/components/CategoryScoreBar";
import { ConfirmDialog } from "@/components/ConfirmDialog";
import { FadeIn } from "@/components/motion/FadeIn";
import { api, ApiError } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import {
  ALL_ENGINE_CODES,
  ALL_MODELS,
  CAR_BRANDS,
  CAR_MODELS,
  ENGINE_CODES,
} from "@/lib/car-data";
import type { ReportQuery, VehicleReport, Verdict } from "@/types";

const VERDICT_META: Record<
  Verdict,
  { label: string; className: string; dotClassName: string }
> = {
  alinabilir: {
    label: "ALINABİLİR",
    className: "bg-success/10 text-success",
    dotClassName: "bg-success",
  },
  pazarlikla_alinir: {
    label: "PAZARLIKLA ALINIR",
    className: "bg-accent/10 text-accent",
    dotClassName: "bg-accent",
  },
  dikkatli_olun: {
    label: "DİKKATLİ OLUN",
    className: "bg-danger/10 text-danger",
    dotClassName: "bg-danger",
  },
  veri_yok: {
    label: "VERİ YOK",
    className: "bg-surface-muted text-foreground-muted",
    dotClassName: "bg-foreground-muted",
  },
};

const DATA_CONFIDENCE_TEXT: Record<string, string> = {
  high: "Bu rapor geniş bir kayıt tabanına dayanıyor.",
  medium: "Bu rapor sınırlı sayıda kayda dayanıyor.",
  low: "Bu rapor az sayıda kayda dayanıyor; kesin sonuç olarak okuma.",
};

const emptyForm = { brand: "", model: "", engine_code: "", year: "", mileage_km: "" };

export default function VehicleReportPage() {
  const { token } = useAuth();
  const [form, setForm] = useState(emptyForm);
  const [report, setReport] = useState<VehicleReport | null>(null);
  const [history, setHistory] = useState<ReportQuery[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [confirmClear, setConfirmClear] = useState(false);
  const [clearing, setClearing] = useState(false);

  useEffect(() => {
    if (!token) return;
    api.listReportQueries(token).then(setHistory).catch(() => null);
  }, [token]);

  async function runReport(values: typeof emptyForm) {
    if (!values.brand.trim() || !values.model.trim()) {
      setError("Marka ve model gerekli.");
      return;
    }
    setError(null);
    setLoading(true);
    try {
      const result = await api.vehicleReport(
        {
          brand: values.brand.trim(),
          model: values.model.trim(),
          engine_code: values.engine_code.trim() || undefined,
          year: values.year ? Number(values.year) : undefined,
          mileage_km: values.mileage_km ? Number(values.mileage_km) : undefined,
        },
        // Token gönderilirse backend sorguyu geçmişe kaydeder.
        token ?? undefined
      );
      setReport(result);
      if (token) api.listReportQueries(token).then(setHistory).catch(() => null);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Rapor oluşturulamadı.");
    } finally {
      setLoading(false);
    }
  }

  function onSubmit(e: FormEvent) {
    e.preventDefault();
    runReport(form);
  }

  /**
   * Geçmişten bir kayda tıklayınca formu doldurup raporu YENİDEN hesaplar.
   * Rapor saklanmıyor çünkü deterministik üretiliyor; böylece veritabanı
   * büyüdükçe eski sorgu da güncel veriyle iyileşir.
   */
  function rerun(query: ReportQuery) {
    const values = {
      brand: query.brand,
      model: query.model,
      engine_code: query.engine_code ?? "",
      year: query.year?.toString() ?? "",
      mileage_km: query.mileage_km?.toString() ?? "",
    };
    setForm(values);
    runReport(values);
  }

  async function clearHistory() {
    if (!token) return;
    setClearing(true);
    try {
      await api.clearReportQueries(token);
      setHistory([]);
      setConfirmClear(false);
    } catch {
      // Silme başarısızsa listeyi sunucudaki gerçek durumla tazele --
      // ekranda silinmiş görünüp aslında duran kayıt bırakmamalıyız.
      api.listReportQueries(token).then(setHistory).catch(() => null);
    } finally {
      setClearing(false);
    }
  }

  async function deleteQuery(query: ReportQuery) {
    if (!token) return;
    setHistory((prev) => prev.filter((q) => q.id !== query.id));
    try {
      await api.deleteReportQuery(query.id, token);
    } catch {
      // Silme başarısızsa listeyi sunucudaki gerçek durumla tazele.
      api.listReportQueries(token).then(setHistory).catch(() => null);
    }
  }

  const engineMissing = form.engine_code.trim() === "";

  return (
    <>
      <Navbar />
      <main className="flex-1">
        <div className="mx-auto max-w-3xl px-6 py-12">
          <FadeIn>
            <h1 className="text-3xl font-semibold tracking-tight">
              Satın alma öncesi rapor
            </h1>
            <p className="mt-2 text-foreground-muted leading-relaxed">
              Almayı düşündüğün aracın bilgilerini gir; bilinen kronik arızaları,
              sistem bazlı risk skorunu, satıcıya soracağın soruları ve kontrol
              listesini tek ekranda gör.
            </p>
          </FadeIn>

          <FadeIn delay={0.08}>
            <form
              onSubmit={onSubmit}
              className="mt-8 rounded-2xl border border-border bg-surface p-6"
            >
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

              <div className="mt-4">
                <Autocomplete
                  label="Motor / donanım"
                  required
                  placeholder="Motor kodu giriniz"
                  suggestions={ENGINE_CODES[form.brand] ?? ALL_ENGINE_CODES}
                  value={form.engine_code}
                  onChange={(v) => setForm({ ...form, engine_code: v })}
                />
                {engineMissing && (
                  <div className="mt-2 flex gap-2 rounded-lg bg-accent/10 px-3 py-2.5">
                    <Info size={15} className="mt-0.5 shrink-0 text-accent" />
                    <p className="text-xs leading-relaxed text-foreground-muted">
                      Motor kodunu girmen rapor doğruluğunu belirgin artırır. Aynı
                      modelin 1.6 dizeli ile 2.0 benzinlisi tamamen farklı arızalar
                      yaşar.
                    </p>
                  </div>
                )}
              </div>

              <div className="mt-4 grid gap-4 sm:grid-cols-2">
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

              {error && <p className="mt-4 text-sm text-danger">{error}</p>}

              <Button type="submit" loading={loading} className="mt-5 w-full">
                <ClipboardList size={16} />
                Raporu oluştur
              </Button>
            </form>
          </FadeIn>

          {report && (
            <div className="mt-10 flex flex-col gap-4">
              <VerdictCard report={report} />

              <SectionCard
                icon={Gauge}
                title="Sistem bazlı risk"
                /* Eski metin "Yüksek puan = kayıt yok" diyordu; skorlama
                   değişikliğinden sonra bu yanlış. Kaydı olan kategori puan
                   alır, kaydı olmayan hiç puan almaz (null). */
                subtitle="Yüksek puan = bu sistemde daha az/hafif kayıt. Kaydı olmayan sistemler puansız gösterilir."
              >
                {report.category_scores.map((c) => (
                  <CategoryScoreBar
                    key={c.category}
                    label={c.label}
                    score={c.score}
                    issueCount={c.issue_count}
                  />
                ))}
              </SectionCard>

              {report.top_risks.length > 0 && (
                <SectionCard
                  icon={AlertTriangle}
                  title="Öne çıkan riskler"
                  subtitle="En çok doğrulanmış kayıtlar"
                >
                  {report.top_risks.map((issue) => (
                    <div key={issue.id} className="mb-4 last:mb-0">
                      <p className="text-sm font-medium">{issue.title}</p>
                      <p className="mt-0.5 text-sm leading-relaxed text-foreground-muted">
                        {issue.symptom}
                      </p>
                      <div className="mt-1.5 flex items-center gap-3 text-xs text-foreground-muted">
                        {issue.estimated_cost_min_try != null &&
                          issue.estimated_cost_max_try != null && (
                            <span className="font-semibold">
                              {issue.estimated_cost_min_try.toLocaleString("tr-TR")}–
                              {issue.estimated_cost_max_try.toLocaleString("tr-TR")} TL
                            </span>
                          )}
                        <span className="inline-flex items-center gap-1">
                          <ShieldCheck size={12} />
                          {issue.verification_count} doğrulama
                        </span>
                      </div>
                    </div>
                  ))}
                </SectionCard>
              )}

              {report.seller_questions.length > 0 && (
                <SectionCard
                  icon={HelpCircle}
                  title="Satıcıya sorulacaklar"
                  subtitle="Bu araca özel, kayıtlardan türetildi"
                >
                  <BulletList items={report.seller_questions} icon={HelpCircle} />
                </SectionCard>
              )}

              {report.inspection_checklist.length > 0 && (
                <SectionCard
                  icon={CheckSquare}
                  title="Kontrol rehberi"
                  subtitle="Muayene ve test sürüşünde bakılacaklar"
                >
                  <BulletList items={report.inspection_checklist} icon={CheckSquare} />
                </SectionCard>
              )}

              <DataSourceNote report={report} />
            </div>
          )}

          {history.length > 0 && (
            <section className="mt-12">
              <div className="flex items-baseline justify-between gap-3">
                <h2 className="font-medium">Sorgulama geçmişi</h2>
                <div className="flex items-baseline gap-3">
                  <span className="text-sm text-foreground-muted">
                    {history.length} kayıt
                  </span>
                  <button
                    type="button"
                    onClick={() => setConfirmClear(true)}
                    className="text-sm text-foreground-muted underline-offset-2 transition-colors hover:text-danger hover:underline"
                  >
                    Tümünü temizle
                  </button>
                </div>
              </div>
              <div className="mt-4 flex flex-col gap-2">
                {history.map((query) => (
                  <HistoryRow
                    key={query.id}
                    query={query}
                    onOpen={() => rerun(query)}
                    onDelete={() => deleteQuery(query)}
                  />
                ))}
              </div>
            </section>
          )}
        </div>
      </main>
      <Footer />

      <ConfirmDialog
        open={confirmClear}
        title="Sorgulama geçmişi temizlensin mi?"
        // Sayıyı yazmak önemli: kullanıcı ne kaybedeceğini bilmeli.
        description={`${history.length} kayıt kalıcı olarak silinecek. Bu işlem geri alınamaz — ama raporlar deterministik üretildiği için aynı aracı tekrar sorgulayabilirsin.`}
        confirmLabel="Tümünü sil"
        destructive
        busy={clearing}
        onConfirm={clearHistory}
        onCancel={() => setConfirmClear(false)}
      />
    </>
  );
}

function VerdictCard({ report }: { report: VehicleReport }) {
  const meta = VERDICT_META[report.verdict] ?? VERDICT_META.veri_yok;
  const scoreColor =
    report.overall_score >= 70
      ? "var(--success)"
      : report.overall_score >= 40
        ? "var(--accent)"
        : "var(--danger)";

  return (
    <FadeIn>
      <div className="rounded-2xl border border-border bg-surface p-6">
        <div className="flex items-start gap-5">
          {report.verdict !== "veri_yok" && (
            <div
              className="flex h-16 w-16 shrink-0 items-center justify-center rounded-full border-4"
              style={{ borderColor: scoreColor }}
            >
              <span className="text-lg font-bold tabular-nums" style={{ color: scoreColor }}>
                {report.overall_score}
              </span>
            </div>
          )}
          <div className="min-w-0">
            <span
              className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-bold tracking-wide ${meta.className}`}
            >
              <span className={`h-1.5 w-1.5 rounded-full ${meta.dotClassName}`} />
              {meta.label}
            </span>
            <p className="mt-2.5 font-medium">
              {[report.brand, report.model, report.engine_code, report.year]
                .filter(Boolean)
                .join(" · ")}
            </p>
            <p className="text-sm text-foreground-muted">
              {report.known_issues.length} bilinen kronik arıza kaydı
            </p>
          </div>
        </div>
        <p className="mt-4 text-sm leading-relaxed">{report.verdict_reason}</p>
      </div>
    </FadeIn>
  );
}

function SectionCard({
  icon: Icon,
  title,
  subtitle,
  children,
}: {
  icon: React.ComponentType<{ size?: number; className?: string }>;
  title: string;
  subtitle: string;
  children: React.ReactNode;
}) {
  return (
    <FadeIn>
      <div className="rounded-2xl border border-border bg-surface p-6">
        <div className="flex items-start gap-3">
          <Icon size={18} className="mt-0.5 text-brand" />
          <div>
            <h3 className="font-medium">{title}</h3>
            <p className="text-sm text-foreground-muted">{subtitle}</p>
          </div>
        </div>
        <div className="mt-5">{children}</div>
      </div>
    </FadeIn>
  );
}

function BulletList({
  items,
  icon: Icon,
}: {
  items: string[];
  icon: React.ComponentType<{ size?: number; className?: string }>;
}) {
  return (
    <ul className="flex flex-col gap-3">
      {items.map((item) => (
        <li key={item} className="flex gap-2.5">
          <Icon size={15} className="mt-0.5 shrink-0 text-foreground-muted" />
          <span className="text-sm leading-relaxed">{item}</span>
        </li>
      ))}
    </ul>
  );
}

/**
 * Raporun ne kadar veriye dayandığını dürüstçe gösterir.
 *
 * Bilinçli bir tercih: "12 kayıt, 340 doğrulama" demek ile "yapay zeka böyle
 * diyor" demek arasında güven farkı var. Az veriyle üretilmiş bir raporu
 * kesin gibi sunmuyoruz.
 */
function DataSourceNote({ report }: { report: VehicleReport }) {
  return (
    <div className="rounded-xl bg-surface-muted p-4">
      <p className="flex items-center gap-2 text-xs font-semibold text-foreground-muted">
        <ShieldCheck size={14} />
        {report.known_issues.length} kayıt · {report.total_verifications} doğrulama
      </p>
      <p className="mt-1.5 text-xs leading-relaxed text-foreground-muted">
        {DATA_CONFIDENCE_TEXT[report.data_confidence] ?? DATA_CONFIDENCE_TEXT.low} Bu
        rapor bir ön bilgilendirmedir ve yetkili serviste yapılacak fiziksel
        muayenenin yerini tutmaz.
      </p>
    </div>
  );
}

function HistoryRow({
  query,
  onOpen,
  onDelete,
}: {
  query: ReportQuery;
  onOpen: () => void;
  onDelete: () => void;
}) {
  const meta = VERDICT_META[query.verdict] ?? VERDICT_META.veri_yok;
  const date = new Date(query.created_at).toLocaleDateString("tr-TR");

  return (
    <div className="flex items-center gap-3 rounded-xl border border-border bg-surface p-3 transition-colors hover:border-brand">
      <button type="button" onClick={onOpen} className="flex min-w-0 flex-1 items-center gap-3 text-left">
        <span
          className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-lg text-sm font-bold tabular-nums ${meta.className}`}
        >
          {/* Kayıt bulunamamış sorguda skor gösterme: 100 yazmak
              "temiz araç" izlenimi verirdi, oysa elimizde veri yok. */}
          {query.verdict === "veri_yok" ? "–" : query.overall_score}
        </span>
        <span className="min-w-0">
          <span className="block truncate text-sm font-medium">
            {query.brand} {query.model}
          </span>
          <span className="block truncate text-xs text-foreground-muted">
            {[
              query.engine_code,
              query.year,
              query.mileage_km ? `${query.mileage_km.toLocaleString("tr-TR")} km` : null,
            ]
              .filter(Boolean)
              .join(" · ")}
          </span>
        </span>
      </button>
      <span className="shrink-0 text-xs text-foreground-muted">{date}</span>
      <button
        type="button"
        onClick={onDelete}
        aria-label="Sorguyu sil"
        className="shrink-0 rounded-md p-1.5 text-foreground-muted transition-colors hover:bg-danger/10 hover:text-danger"
      >
        <Trash2 size={15} />
      </button>
    </div>
  );
}
