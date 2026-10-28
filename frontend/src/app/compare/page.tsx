"use client";

import { Suspense, useState, type FormEvent } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { AlertTriangle, ArrowRight, Columns3, Info, Plus, ShieldCheck, X } from "lucide-react";
import { PublicPageShell } from "@/components/PublicPageShell";
import { VehiclePicker, type VehicleSelection } from "@/components/VehiclePicker";
import { NoDataNotice } from "@/components/NoDataNotice";
import { Button } from "@/components/ui/Button";
import { FadeIn } from "@/components/motion/FadeIn";
import { api } from "@/lib/api";
import type { CategorySummary, VehicleReport } from "@/types";

const MIN_SLOTS = 2;
const MAX_SLOTS = 3;
const EMPTY: VehicleSelection = { brand: "", model: "", engine_code: "", year: "" };

const CONFIDENCE_TEXT: Record<string, string> = {
  high: "Geniş kayıt tabanı",
  medium: "Sınırlı kayıt",
  low: "Az kayıt — kesin okuma",
};

type Column =
  | { state: "ready"; vehicle: VehicleSelection; report: VehicleReport }
  | { state: "failed"; vehicle: VehicleSelection };

function label(v: VehicleSelection): string {
  return [v.brand, v.model, v.engine_code, v.year].filter(Boolean).join(" · ");
}

function reportHref(v: VehicleSelection): string {
  const q = new URLSearchParams();
  for (const [key, value] of Object.entries(v)) if (value) q.set(key, value);
  return `/vehicle-report?${q.toString()}`;
}

/**
 * Model karşılaştırma -- PUAN YOK, KAZANAN YOK.
 *
 * İki aracın ham kayıt sayısını yan yana koymak, alembic 0008'de kaldırılan
 * skorun gizli geri dönüşü olurdu: "Corolla 63 kayıt, Clio 0 kayıt" bir
 * güvenilirlik farkı değil, satış hacmi ve veri kaynağı farkıdır (NHTSA
 * ABD pazarı; Clio orada satılmıyor). Bu yüzden sütunlar sayıyla değil
 * içerikle karşılaştırılır: her sistemde o araçta NEYE dikkat edileceği,
 * ve paydası/baseline'ı olan tek ölçüm olan muayene istatistikleri.
 */
export default function ComparePage() {
  return (
    <Suspense>
      <CompareContent />
    </Suspense>
  );
}

function CompareContent() {
  const searchParams = useSearchParams();
  // Rapor sayfasındaki "başka bir araçla karşılaştır" bağlantısı ilk aracı
  // doldurur.
  const [slots, setSlots] = useState<VehicleSelection[]>(() => {
    const first: VehicleSelection = {
      brand: searchParams.get("brand") ?? "",
      model: searchParams.get("model") ?? "",
      engine_code: searchParams.get("engine_code") ?? "",
      year: searchParams.get("year") ?? "",
    };
    return [first, { ...EMPTY }];
  });
  const [columns, setColumns] = useState<Column[] | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function update(i: number, v: VehicleSelection) {
    setSlots((prev) => prev.map((s, j) => (j === i ? v : s)));
  }

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    const chosen = slots.filter((s) => s.brand.trim() && s.model.trim());
    if (chosen.length < MIN_SLOTS) {
      setError("Karşılaştırmak için en az iki aracın marka ve modelini seç.");
      return;
    }
    setError(null);
    setLoading(true);
    // Token gönderilmiyor: karşılaştırma, kullanıcının sorgulama geçmişine
    // her araç için ayrı bir kayıt düşmemeli.
    const results = await Promise.allSettled(
      chosen.map((v) =>
        api.vehicleReport({
          brand: v.brand.trim(),
          model: v.model.trim(),
          engine_code: v.engine_code.trim() || undefined,
          year: v.year ? Number(v.year) : undefined,
        })
      )
    );
    setColumns(
      results.map((r, i) =>
        r.status === "fulfilled"
          ? { state: "ready", vehicle: chosen[i], report: r.value }
          : { state: "failed", vehicle: chosen[i] }
      )
    );
    setLoading(false);
  }

  return (
    <PublicPageShell>
      <div className="mx-auto max-w-6xl px-6 py-12">
        <FadeIn>
          <span className="inline-flex items-center gap-1.5 text-xs font-medium text-brand bg-brand/10 border border-brand/20 px-3 py-1 rounded-full">
            <Columns3 size={13} />
            Herkese açık — hesap gerekmez
          </span>
          <h1 className="font-display mt-5 text-3xl font-semibold tracking-tight">
            Araç karşılaştırma
          </h1>
          <p className="mt-3 max-w-2xl text-foreground-muted leading-relaxed">
            Aklındaki 2–3 aracı bilinen arızalar ve zorunlu muayene istatistikleri
            üzerinden yan yana gör. Puan ya da “kazanan” yok — her sistemde neye
            dikkat etmen gerektiğini gösteriyoruz.
          </p>
        </FadeIn>

        <FadeIn delay={0.08}>
          <form onSubmit={onSubmit} className="mt-8">
            <div className="grid gap-4 md:grid-cols-3">
              {slots.map((slot, i) => (
                <div key={i} className="card relative p-5">
                  <div className="mb-3 flex items-center justify-between">
                    <p className="overline">{i + 1}. araç</p>
                    {slots.length > MIN_SLOTS && (
                      <button
                        type="button"
                        aria-label={`${i + 1}. aracı kaldır`}
                        onClick={() => setSlots((prev) => prev.filter((_, j) => j !== i))}
                        className="rounded-md p-1 text-foreground-muted hover:bg-surface-muted hover:text-foreground"
                      >
                        <X size={14} />
                      </button>
                    )}
                  </div>
                  <VehiclePicker value={slot} onChange={(v) => update(i, v)} />
                </div>
              ))}
              {slots.length < MAX_SLOTS && (
                <button
                  type="button"
                  onClick={() => setSlots((prev) => [...prev, { ...EMPTY }])}
                  className="flex min-h-40 flex-col items-center justify-center gap-2 rounded-[22px] border border-dashed border-border-strong text-sm text-foreground-muted transition-colors hover:border-brand/40 hover:text-foreground"
                >
                  <Plus size={18} />
                  Araç ekle
                </button>
              )}
            </div>
            {error && <p className="mt-4 text-sm text-danger">{error}</p>}
            <Button type="submit" loading={loading} className="mt-5 w-full md:w-auto">
              <Columns3 size={16} />
              Karşılaştır
            </Button>
          </form>
        </FadeIn>

        {columns && <ComparisonTable columns={columns} />}
      </div>
    </PublicPageShell>
  );
}

function ComparisonTable({ columns }: { columns: Column[] }) {
  const ready = columns.filter((c): c is Extract<Column, { state: "ready" }> => c.state === "ready");

  // Sistem satırları: tüm araçlardaki kategorilerin birleşimi; güvenlik
  // sistemleri önce (rapordaki okuma sırasıyla aynı).
  const categories = new Map<string, { label: string; safety: boolean }>();
  for (const c of ready)
    for (const s of c.report.category_summaries)
      categories.set(s.category, { label: s.label, safety: s.safety_critical });
  const categoryRows = [...categories.entries()].sort(
    ([, a], [, b]) => Number(b.safety) - Number(a.safety) || a.label.localeCompare(b.label, "tr")
  );

  const sources = [...new Set(ready.flatMap((c) => c.report.inspection_sources))];
  const uncovered = [...new Set(ready.flatMap((c) => c.report.inspection_uncovered))];
  // Tüm satırlar AYNI sütun genişliklerini kullanmalı: satır başına
  // `min-w-max` her satırın genişliğini kendi en uzun metnine göre ayrı
  // hesaplıyordu ve uzun bir başlık o satırın sütunlarını kaydırıyordu.
  const gridStyle = { gridTemplateColumns: `repeat(${columns.length}, minmax(0, 1fr))` };
  const tableMinWidth = columns.length * 260;

  return (
    <FadeIn className="mt-10">
      <div className="flex gap-2.5 rounded-xl border border-accent/20 bg-accent/5 p-4 text-sm leading-relaxed text-foreground-muted">
        <Info size={16} className="mt-0.5 shrink-0 text-accent" />
        <p>
          <strong className="text-foreground">Kayıt sayıları araçlar arasında kıyaslanamaz.</strong>{" "}
          Çok satan bir modelde daha çok bildirim birikir; bazı modeller (ör. ABD’de
          satılmayanlar) şikâyet veritabanlarında hiç yer almaz. Bu yüzden aşağıda
          sayıları değil, her sistemde neye bakman gerektiğini karşılaştırıyoruz.
          Paydası olan tek ölçüm muayene istatistikleridir.
        </p>
      </div>

      <div className="mt-6 overflow-x-auto pb-2">
        <div style={{ minWidth: tableMinWidth }}>
        <div className="grid gap-x-4" style={gridStyle}>
          {columns.map((c, i) => (
            <div key={i} className="card p-5">
              <p className="font-display font-semibold">{label(c.vehicle)}</p>
              {c.state === "failed" ? (
                <p className="mt-2 text-sm text-danger">Bu aracın verisi yüklenemedi.</p>
              ) : (
                <>
                  <p className="mt-1 text-xs text-foreground-muted">
                    {CONFIDENCE_TEXT[c.report.data_confidence] ?? CONFIDENCE_TEXT.low} ·{" "}
                    {c.report.issue_count} kayıt
                  </p>
                  {c.report.issue_count === 0 && !c.report.inspection_data_available && (
                    <div className="mt-3">
                      <NoDataNotice headline="Bu araç için kayıtlı arıza ya da muayene verisi yok." />
                    </div>
                  )}
                  <Link
                    href={reportHref(c.vehicle)}
                    className="mt-3 inline-flex items-center gap-1 text-sm font-medium text-brand hover:text-brand-strong"
                  >
                    Ayrıntılı rapor
                    <ArrowRight size={14} />
                  </Link>
                </>
              )}
            </div>
          ))}
        </div>

        {categoryRows.length > 0 && (
          <SectionTitle title="Sistem bazında bilinen arızalar" subtitle="Her sistemde en çok doğrulanmış kayıtlar" />
        )}
        {categoryRows.map(([category, meta]) => (
          <div key={category} className="mt-3">
            <p className="mb-2 flex items-center gap-1.5 text-sm font-medium">
              {meta.safety && <AlertTriangle size={14} className="text-danger" />}
              {meta.label}
            </p>
            <div className="grid gap-x-4" style={gridStyle}>
              {columns.map((c, i) => (
                <div key={i} className="min-w-0 break-words rounded-xl border border-border bg-surface p-4 text-sm">
                  {c.state === "ready" ? (
                    <CategoryCell
                      summary={c.report.category_summaries.find((s) => s.category === category)}
                    />
                  ) : (
                    <span className="text-foreground-dim">—</span>
                  )}
                </div>
              ))}
            </div>
          </div>
        ))}

        <SectionTitle
          title="Zorunlu muayene"
          subtitle="Aynı yaştaki araçların ortalamasının belirgin üstündeki sistemler"
        />
        <div className="grid gap-x-4" style={gridStyle}>
          {columns.map((c, i) => (
            <div key={i} className="min-w-0 break-words rounded-xl border border-border bg-surface p-4 text-sm">
              {c.state === "ready" ? <InspectionCell report={c.report} /> : <span className="text-foreground-dim">—</span>}
            </div>
          ))}
        </div>
        </div>
      </div>

      {uncovered.length > 0 && (
        <p className="mt-4 rounded-lg bg-surface-muted p-3 text-xs leading-relaxed text-foreground-muted">
          Muayene verisi yol güvenliği muayenesinden gelir ve{" "}
          <span className="font-medium text-foreground">{uncovered.join(" ile ")}</span>{" "}
          hakkında hiçbir şey söylemez. Bu sistemlerde sorun olmadığı anlamına gelmez —
          ölçülmemiştir.
        </p>
      )}
      {sources.map((s) => (
        <p key={s} className="mt-2 text-[11px] leading-relaxed text-foreground-dim">
          {s}
        </p>
      ))}
      <p className="mt-4 flex items-center gap-1.5 text-xs text-foreground-muted">
        <ShieldCheck size={13} />
        Bu karşılaştırma bir ön bilgilendirmedir; yetkili serviste ekspertizin yerini tutmaz.
      </p>
    </FadeIn>
  );
}

function SectionTitle({ title, subtitle }: { title: string; subtitle: string }) {
  return (
    <div className="mt-8 mb-1">
      <h2 className="font-display font-semibold">{title}</h2>
      <p className="text-sm text-foreground-muted">{subtitle}</p>
    </div>
  );
}

function CategoryCell({ summary }: { summary: CategorySummary | undefined }) {
  if (!summary) return <span className="text-foreground-dim">Bu sistemde kayıt yok</span>;
  return (
    <ul className="flex flex-col gap-2">
      {summary.top_issues.map((issue) => (
        <li key={issue.id}>
          <p className="leading-snug">{issue.title}</p>
          {/* Editoryal kayıtların doğrulama sayacı 0'dan başlar; "0
              doğrulama" yazmak kaydı değersiz gösterirdi. */}
          {issue.verification_count > 0 && (
            <p className="mt-0.5 text-xs text-foreground-dim">{issue.verification_count} doğrulama</p>
          )}
        </li>
      ))}
      {summary.issue_count > summary.top_issues.length && (
        <li className="text-xs text-foreground-muted">
          +{summary.issue_count - summary.top_issues.length} kayıt daha (ayrıntılı raporda)
        </li>
      )}
    </ul>
  );
}

function InspectionCell({ report }: { report: VehicleReport }) {
  if (!report.inspection_data_available)
    return <span className="text-foreground-dim">Muayene verisi yok</span>;
  if (report.inspection_stats.length === 0)
    return <span className="text-foreground-muted">Belirgin sapma yok</span>;
  return (
    <ul className="flex flex-col gap-2">
      {report.inspection_stats.map((stat) => (
        <li key={`${stat.category}-${stat.vehicle_age_years}`}>
          <p className="leading-snug">{stat.component_label}</p>
          <p className="mt-0.5 text-xs">
            <span className="font-semibold text-danger">
              {stat.relative_risk.toLocaleString("tr-TR", { maximumFractionDigits: 1 })}× ortalama
            </span>{" "}
            <span className="text-foreground-dim">
              (%{(stat.failure_rate * 100).toFixed(1)} — ort. %{(stat.baseline_rate * 100).toFixed(1)})
            </span>
          </p>
        </li>
      ))}
    </ul>
  );
}
