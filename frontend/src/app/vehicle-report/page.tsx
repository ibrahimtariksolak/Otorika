"use client";

import { Suspense, useEffect, useState, type FormEvent } from "react";
import { useSearchParams } from "next/navigation";
import {
  AlertTriangle,
  CheckSquare,
  ClipboardList,
  Columns3,
  Gauge,
  HelpCircle,
  Info,
  Printer,
  ShieldCheck,
  Stamp,
  Trash2,
} from "lucide-react";
import Link from "next/link";
import { PublicPageShell } from "@/components/PublicPageShell";
import { Input } from "@/components/ui/Input";
import { Button } from "@/components/ui/Button";
import { VehiclePicker } from "@/components/VehiclePicker";
import { ConfirmDialog } from "@/components/ConfirmDialog";
import { NoDataNotice } from "@/components/NoDataNotice";
import { Chip } from "@/components/ui/Chip";
import { FadeIn } from "@/components/motion/FadeIn";
import { api, ApiError } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import type { ReportQuery, VehicleReport } from "@/types";

const DATA_CONFIDENCE_TEXT: Record<string, string> = {
  high: "Bu rapor geniş bir kayıt tabanına dayanıyor.",
  medium: "Bu rapor sınırlı sayıda kayda dayanıyor.",
  low: "Bu rapor az sayıda kayda dayanıyor; kesin sonuç olarak okuma.",
};

type ReportForm = {
  brand: string;
  model: string;
  engine_code: string;
  year: string;
  mileage_km: string;
};

/**
 * `/vehicle-report?brand=...&model=...` -- karşılaştırma ekranındaki
 * "ayrıntılı rapor" bağlantısı aracı tekrar seçtirmeden raporu açar.
 */
function formFromParams(params: URLSearchParams): ReportForm {
  return {
    brand: params.get("brand") ?? "",
    model: params.get("model") ?? "",
    engine_code: params.get("engine_code") ?? "",
    year: params.get("year") ?? "",
    mileage_km: params.get("mileage_km") ?? "",
  };
}

export default function VehicleReportPage() {
  // useSearchParams statik sayfada Suspense sınırı ister.
  return (
    <Suspense>
      <VehicleReportContent />
    </Suspense>
  );
}

function VehicleReportContent() {
  const { token } = useAuth();
  const searchParams = useSearchParams();
  const [form, setForm] = useState(() =>
    formFromParams(new URLSearchParams(searchParams.toString()))
  );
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

  // Bağlantıyla gelindiyse raporu kendiliğinden aç. Token BİLEREK
  // gönderilmiyor: bu, kullanıcının formdan başlattığı bir sorgu değil,
  // bir bağlantının açılışı -- sorgulama geçmişine yazılmamalı.
  useEffect(() => {
    const initial = formFromParams(new URLSearchParams(searchParams.toString()));
    if (!initial.brand || !initial.model) return;
    let cancelled = false;
    api
      .vehicleReport({
        brand: initial.brand,
        model: initial.model,
        engine_code: initial.engine_code || undefined,
        year: initial.year ? Number(initial.year) : undefined,
        mileage_km: initial.mileage_km ? Number(initial.mileage_km) : undefined,
      })
      .then((result) => !cancelled && setReport(result))
      .catch(() => !cancelled && setError("Rapor oluşturulamadı."));
    return () => {
      cancelled = true;
    };
  }, [searchParams]);

  async function runReport(values: ReportForm) {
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

  return (
    <>
    {/* action={<></>}: varsayılan üst çubuk eylemi zaten bu sayfaya
        götürüyor -- üzerindeyken kendine giden bir buton göstermenin
        anlamı yok. */}
    <PublicPageShell action={<></>}>
        <div className="mx-auto max-w-3xl px-6 py-12">
          <FadeIn>
            <h1 className="font-display text-3xl font-semibold tracking-tight">
              Satın alma öncesi rapor
            </h1>
            <p className="mt-2 text-foreground-muted leading-relaxed">
              Almayı düşündüğün aracın bilgilerini gir; bilinen kronik arızaları,
              satıcıya soracağın soruları ve muayene kontrol listesini tek
              ekranda gör. Puan vermiyoruz — kayıtları olduğu gibi gösteriyoruz.
            </p>
          </FadeIn>

          <FadeIn delay={0.08}>
            <form onSubmit={onSubmit} className="card mt-8 p-6 print:hidden">
              <VehiclePicker
                value={{
                  brand: form.brand,
                  model: form.model,
                  engine_code: form.engine_code,
                  year: form.year,
                }}
                onChange={(v) => setForm({ ...form, ...v })}
              />

              <div className="mt-4">
                <Input
                  label="Kilometre (opsiyonel)"
                  type="number"
                  min={0}
                  max={3000000}
                  placeholder="Kilometre giriniz (ör. 120000)"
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
              {/* Kontrol listesi ve satıcı soruları ekspertize/galeriye
                  götürülmek üzere kâğıda çıkarılabilsin; yazdırmada
                  gezinme, form ve geçmiş gizlenir (bkz. globals.css). */}
              <div className="flex flex-wrap items-center justify-end gap-3 print:hidden">
                <Link
                  href={`/compare?${new URLSearchParams(
                    Object.entries({
                      brand: report.brand,
                      model: report.model,
                      engine_code: report.engine_code ?? "",
                      year: report.year?.toString() ?? "",
                    }).filter(([, v]) => v)
                  ).toString()}`}
                  className="inline-flex items-center gap-1.5 text-sm font-medium text-brand hover:text-brand-strong"
                >
                  <Columns3 size={15} />
                  Başka bir araçla karşılaştır
                </Link>
                <Button variant="secondary" onClick={() => window.print()}>
                  <Printer size={15} />
                  Yazdır / PDF olarak kaydet
                </Button>
              </div>
              <CoverageCard report={report} />

              {report.category_summaries.length > 0 && (
                <SectionCard
                  icon={Gauge}
                  title="Hangi sistemlerde kayıt var"
                  subtitle="Kayıt sayısı — puan değil. Güvenlik sistemleri önce listelenir."
                >
                  <div className="flex flex-col gap-2.5">
                    {report.category_summaries.map((c) => (
                      <div
                        key={c.category}
                        className="flex items-center justify-between gap-3"
                      >
                        <span className="flex items-center gap-2 text-sm">
                          {c.safety_critical && (
                            <AlertTriangle size={14} className="text-danger" />
                          )}
                          {c.label}
                        </span>
                        <span className="text-sm tabular-nums text-foreground-muted">
                          {c.issue_count} kayıt
                        </span>
                      </div>
                    ))}
                  </div>
                </SectionCard>
              )}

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
                        {/* Editoryal kayıtların sayacı 0'dan başlar; "0
                            doğrulama" kaydı değersiz gösterirdi. */}
                        {issue.verification_count > 0 && (
                          <span className="inline-flex items-center gap-1">
                            <ShieldCheck size={12} />
                            {issue.verification_count} doğrulama
                          </span>
                        )}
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

              <InspectionStatsSection report={report} />

              <DataSourceNote report={report} />
            </div>
          )}

          {history.length > 0 && (
            <section className="mt-12 print:hidden">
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
    </PublicPageShell>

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

/**
 * Raporun başlık kartı: PUAN DEĞİL, VERİ KAPSAMI.
 *
 * Eskiden burada 0-100 arası bir skor ve "ALINABİLİR / DİKKATLİ OLUN"
 * hükmü vardı. İkisi de kaldırıldı: şikayet sayısı bir kesirin yalnızca
 * payı, kaç aracın yolda olduğunu bilmiyoruz. Sonuç güvenilirliği değil
 * SATIŞ HACMİNİ ölçüyordu -- Toyota Corolla, dünyanın en çok satan
 * otomobili olduğu için en çok şikayeti de toplayıp "DİKKATLİ OLUN"
 * çıkıyordu.
 *
 * Yerine kullanıcının gerçekten kullanabileceği şey duruyor: kaç kayıt
 * var, kaçı senin motoruna ait, kaçı güvenlik sistemlerinde.
 */
function CoverageCard({ report }: { report: VehicleReport }) {
  const hasIssues = report.issue_count > 0;

  return (
    <FadeIn>
      <div className="card p-6">
        <p className="font-display font-semibold">
          {[report.brand, report.model, report.engine_code, report.year]
            .filter(Boolean)
            .join(" · ")}
        </p>

        {!hasIssues ? (
          <div className="mt-4">
            <NoDataNotice />
          </div>
        ) : (
          <>
            <div className="mt-4 flex flex-wrap gap-2">
              <Chip label={`${report.issue_count} kayıt`} />
              {report.engine_specific_count > 0 && (
                <Chip
                  label={`${report.engine_specific_count} tanesi bu motora ait`}
                  tone="brand"
                />
              )}
              {report.safety_critical_count > 0 && (
                <Chip
                  label={`${report.safety_critical_count} tanesi güvenlik sistemlerinde`}
                  tone="danger"
                />
              )}
            </div>

            {/* Motoru belirtilmemiş kayıtları AÇIKÇA ayırıyoruz: NHTSA
                verisinin %77'sinde motor kodu yok ve bunları "senin
                motorunun sorunu" gibi göstermek yanıltıcı olurdu. */}
            {report.model_wide_count > 0 && (
              <p className="mt-3 flex gap-2 text-xs leading-relaxed text-foreground-muted">
                <Info size={13} className="mt-0.5 shrink-0 text-accent" />
                {report.model_wide_count} kayıt motor belirtilmeden girilmiş;
                bunlar bu modelin geneline ait, seçtiğin motora özel değil.
              </p>
            )}

            <p className="mt-4 text-sm leading-relaxed text-foreground-muted">
              Bu liste bir puan ya da hüküm değildir. Kayıt sayısı, aracın ne
              kadar yaygın olduğuna da bağlıdır — çok satan bir modelde daha
              çok bildirim birikir. Kayıtları tek tek okuyup ekspertizde
              kontrol ettirin.
            </p>
          </>
        )}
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
      <div className="card p-6">
        <div className="flex items-start gap-3">
          <Icon size={18} className="mt-0.5 text-brand" />
          <div>
            <h3 className="font-display font-semibold">{title}</h3>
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
/**
 * Zorunlu muayene istatistikleri (UK MOT).
 *
 * Kronik arıza kayıtlarından AYRI bir bölüm olması bilinçli. İkisi farklı
 * şeyler söylüyor:
 *
 *   Kronik arıza kaydı  -> "Zincir gerdirici baskı yapmıyor, sebebi şu."
 *                          NEDEN'i anlatır, ne yapacağını söyler.
 *   Muayene istatistiği -> "Fren kaynaklı kalma oranı ortalamanın 1,8 katı."
 *                          NEDEN'i söylemez, ama devlet kaydına dayanır.
 *
 * Aynı listeye konsalardı kullanıcı "bu bilgi ne kadar sağlam" sorusunu
 * cevaplayamazdı.
 *
 * Gösterilen sayı MUTLAK ORAN DEĞİL, ortalamaya göre konum. "%18 fren
 * arızası" tek başına anlamsızdır -- ortalama %12 ise kötü, %25 ise iyidir.
 */
function InspectionStatsSection({ report }: { report: VehicleReport }) {
  // ÜÇ DURUM, üçü de farklı söylenir. Eskiden son ikisi aynıydı (bölüm hiç
  // görünmüyordu): "veri yok" ile "veri var, sapma yok" ayırt edilemiyordu.
  if (!report.inspection_data_available) {
    return (
      <p className="flex items-start gap-2 rounded-xl bg-surface-muted p-4 text-xs leading-relaxed text-foreground-muted">
        <Stamp size={14} className="mt-0.5 shrink-0" />
        Bu model için zorunlu muayene istatistiği bulunmuyor. Bu, muayenede
        sorun çıkmadığı anlamına gelmez — yalnızca elimizde ölçüm yok.
      </p>
    );
  }

  if (report.inspection_stats.length === 0) {
    return (
      <SectionCard
        icon={Stamp}
        title="Zorunlu muayene istatistikleri"
        subtitle="Aynı yaştaki araçların ortalamasıyla karşılaştırıldı"
      >
        <p className="text-sm leading-relaxed">
          Muayene verisinde hiçbir sistem, aynı yaştaki araçların ortalamasının
          belirgin üstünde değil.
        </p>
        <InspectionCaveats report={report} />
      </SectionCard>
    );
  }

  return (
    <SectionCard
      icon={Stamp}
      title="Zorunlu muayene istatistikleri"
      subtitle="Ortalamanın üzerinde arıza görülen sistemler"
    >
      <ul className="flex flex-col gap-3">
        {report.inspection_stats.map((stat) => (
          <li
            key={`${stat.category}-${stat.vehicle_age_years}`}
            className="flex items-baseline justify-between gap-4 border-b border-border pb-3 last:border-0 last:pb-0"
          >
            <div className="min-w-0">
              <p className="text-sm font-medium">{stat.component_label}</p>
              <p className="mt-0.5 text-xs text-foreground-muted">
                {stat.vehicle_age_years} yaşındaki araçlar ·{" "}
                {stat.test_count.toLocaleString("tr-TR")} muayene ·{" "}
                {stat.data_year}
              </p>
            </div>
            <div className="shrink-0 text-right">
              <p className="text-sm font-semibold text-danger">
                {stat.relative_risk.toLocaleString("tr-TR", {
                  maximumFractionDigits: 1,
                })}
                × ortalama
              </p>
              <p className="mt-0.5 text-xs text-foreground-muted">
                %{(stat.failure_rate * 100).toFixed(1)} — ortalama %
                {(stat.baseline_rate * 100).toFixed(1)}
              </p>
            </div>
          </li>
        ))}
      </ul>

      <InspectionCaveats report={report} />
    </SectionCard>
  );
}

/**
 * Muayene verisine dayanan HER ifadenin yanında giden iki not.
 *
 * Kapsam uyarısı: bu olmadan kullanıcı, listede motor satırı görmeyince
 * "motorda sorun yok" sanar -- oysa muayene motorun içine hiç bakmaz.
 * "Hiçbir sistem ortalamanın üstünde değil" cümlesi için de geçerli.
 *
 * Atıf: OGL v3.0 veriye dayanan her kullanım için atıf ister.
 */
function InspectionCaveats({ report }: { report: VehicleReport }) {
  return (
    <>
      {report.inspection_uncovered.length > 0 && (
        <p className="mt-4 rounded-lg bg-surface-muted p-3 text-xs leading-relaxed text-foreground-muted">
          Bu veri yol güvenliği muayenesinden gelir ve{" "}
          <span className="font-medium text-foreground">
            {report.inspection_uncovered.join(" ile ")}
          </span>{" "}
          hakkında hiçbir şey söylemez. Bu sistemlerde sorun olmadığı anlamına
          gelmez — ölçülmemiştir.
        </p>
      )}
      {report.inspection_sources.map((source) => (
        <p key={source} className="mt-2 text-[11px] leading-relaxed text-foreground-dim">
          {source}
        </p>
      ))}
    </>
  );
}

function DataSourceNote({ report }: { report: VehicleReport }) {
  return (
    <div className="rounded-xl bg-surface-muted p-4 shadow-sm">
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
  const date = new Date(query.created_at).toLocaleDateString("tr-TR");
  // Rozette artık PUAN değil KAYIT SAYISI var. Güvenlik kategorisinde
  // kayıt varsa kırmızı: sayıdan bağımsız olarak dikkat çekmeli.
  const tone =
    query.issue_count === 0
      ? "bg-surface-muted text-foreground-muted"
      : query.safety_critical_count > 0
        ? "bg-danger/10 text-danger"
        : "bg-brand/10 text-brand";

  return (
    <div className="flex items-center gap-3 rounded-xl border border-border bg-surface p-3 shadow-sm transition-all hover:border-brand/40 hover:shadow-md">
      <button type="button" onClick={onOpen} className="flex min-w-0 flex-1 items-center gap-3 text-left">
        <span
          className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-lg text-sm font-bold tabular-nums ${tone}`}
          title={`${query.issue_count} kayıt`}
        >
          {query.issue_count === 0 ? "–" : query.issue_count}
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
