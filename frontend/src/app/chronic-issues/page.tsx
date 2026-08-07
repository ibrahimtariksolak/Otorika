"use client";

import { useState, type FormEvent } from "react";
import { Database, Search, Sparkles } from "lucide-react";
import { Navbar } from "@/components/Navbar";
import { Footer } from "@/components/Footer";
import { Autocomplete } from "@/components/ui/Autocomplete";
import { TREE_BRANDS, enginesOf, modelsOf } from "@/lib/car-tree";
import { NoDataNotice } from "@/components/NoDataNotice";
import { Button } from "@/components/ui/Button";
import { FadeIn, Stagger, StaggerItem } from "@/components/motion/FadeIn";
import { ConfirmationBar } from "@/components/ConfirmationBar";
import { api, ApiError } from "@/lib/api";
import type { ChronicIssue, ChronicIssueMatch } from "@/types";

/**
 * Kaydın KENDİ güvenilirliği -- aramayla ilgisi YOK.
 *
 * Eskiden yalnızca "Yüksek güven" yazıyordu ve hemen yanında "%2 eşleşme"
 * duruyordu. İki rozet yan yana gelince sistem "senin tarifin bu arızayla
 * yüksek güvenle eşleşiyor" diyormuş gibi okunuyordu. Oysa biri kaydın
 * kaynak kalitesi, diğeri arama benzerliği -- tamamen ayrı şeyler.
 *
 * Etiket artık neyin ölçüldüğünü söylüyor: "Kaynak: yüksek".
 */
const confidenceLabel: Record<string, { text: string; className: string }> = {
  low: { text: "Kaynak: düşük", className: "bg-surface-muted text-foreground-muted" },
  medium: { text: "Kaynak: orta", className: "bg-accent/10 text-accent" },
  high: { text: "Kaynak: yüksek", className: "bg-success/10 text-success" },
};

function IssueCard({ issue, similarity }: { issue: ChronicIssue; similarity?: number }) {
  const conf = confidenceLabel[issue.confidence] ?? confidenceLabel.medium;
  return (
    <div className="rounded-2xl border border-border bg-surface p-5">
      <div className="flex items-start justify-between gap-4">
        <div>
          <p className="text-xs text-foreground-muted">
            {issue.brand} {issue.model}
            {issue.engine_code ? ` · ${issue.engine_code}` : ""}
            {issue.year_from ? ` · ${issue.year_from}-${issue.year_to ?? "günümüz"}` : ""}
          </p>
          <h3 className="mt-1 font-medium">{issue.title}</h3>
          {/*
            Motor kodu olmayan kayıt, modelin TAMAMI için geçerlidir --
            gövde korozyonu, elektrik tesisatı gibi motora bağlı olmayan
            arızalar, ya da kaynağın motor bilgisi vermediği kayıtlar.

            Bunu söylemek şart: kullanıcı motorunu seçtiği hâlde farklı
            motora ait bir kayıt gördüğünü sanıp filtrenin bozuk olduğunu
            düşünürdü.
          */}
          {!issue.engine_code && (
            <span className="mt-1.5 inline-block rounded-full bg-surface-muted px-2 py-0.5 text-xs text-foreground-muted">
              Bu modelin tamamı için
            </span>
          )}
        </div>
        <div className="flex flex-col items-end gap-1 shrink-0">
          {typeof similarity === "number" && (
            <span
              className="rounded-full bg-brand/10 px-2 py-1 text-xs font-medium text-brand"
              title="Tarif ettiğin belirti ile bu kaydın metinsel benzerliği"
            >
              Tarifinle %{Math.round(similarity * 100)} benzer
            </span>
          )}
          <span className={`text-xs font-medium px-2 py-1 rounded-full ${conf.className}`}>
            {conf.text}
          </span>
        </div>
      </div>
      <p className="mt-3 text-sm text-foreground-muted leading-relaxed">
        <span className="font-medium text-foreground">Belirti: </span>
        {issue.symptom}
      </p>
      <p className="mt-1.5 text-sm text-foreground-muted leading-relaxed">
        <span className="font-medium text-foreground">Olası neden: </span>
        {issue.probable_cause}
      </p>
      {(issue.estimated_cost_min_try || issue.estimated_cost_max_try) && (
        <p className="mt-2 text-sm font-medium">
          {issue.estimated_cost_min_try?.toLocaleString("tr-TR")} —{" "}
          {issue.estimated_cost_max_try?.toLocaleString("tr-TR")} TL
        </p>
      )}
      {/* Topluluk katmanının giriş noktası: tek tıkla oy. */}
      <ConfirmationBar
        issueId={issue.id}
        sourceVerificationCount={issue.verification_count}
      />
    </div>
  );
}

export default function ChronicIssuesPage() {
  const [mode, setMode] = useState<"filter" | "similar">("filter");

  const [filterForm, setFilterForm] = useState({ brand: "", model: "", engine_code: "" });
  const [similarForm, setSimilarForm] = useState({
    description: "",
    brand: "",
    model: "",
    engine_code: "",
  });

  const [results, setResults] = useState<ChronicIssue[] | null>(null);
  const [lastQuery, setLastQuery] = useState<{
    brand: string;
    model: string;
    engine_code?: string;
  } | null>(null);
  const [similarResults, setSimilarResults] = useState<ChronicIssueMatch[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function onFilterSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    setSimilarResults(null);
    try {
      const query = {
        brand: filterForm.brand.trim(),
        model: filterForm.model.trim(),
        engine_code: filterForm.engine_code.trim() || undefined,
      };
      const data = await api.searchChronicIssues(query);
      // Sonuç başlığı, ARANAN şeyi gösterir -- kullanıcı arada formu
      // değiştirmiş olabilir ve "3 kayıt" hangi araca ait belirsiz kalırdı.
      setLastQuery(query);
      setResults(data);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Arama başarısız oldu.");
    } finally {
      setLoading(false);
    }
  }

  async function onSimilarSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    setResults(null);
    try {
      const data = await api.similarChronicIssues({
        description: similarForm.description,
        brand: similarForm.brand || undefined,
        model: similarForm.model || undefined,
        engine_code: similarForm.engine_code || undefined,
      });
      setSimilarResults(data);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Arama başarısız oldu.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      <Navbar />
      <main className="flex-1">
        <div className="mx-auto max-w-3xl px-6 py-16">
          <FadeIn>
            <span className="inline-flex items-center gap-1.5 text-xs font-medium text-brand bg-brand/10 px-3 py-1 rounded-full">
              <Database size={13} />
              Herkese açık — hesap gerekmez
            </span>
            <h1 className="mt-5 text-3xl font-semibold tracking-tight">
              Kronik arıza veritabanı
            </h1>
            <p className="mt-3 text-foreground-muted leading-relaxed">
              Marka/model bazlı bilinen kronik arızaları ara, ya da yaşadığın belirtiyi
              tarif et — semantik arama en yakın kayıtları bulsun.
            </p>
          </FadeIn>

          <FadeIn delay={0.08} className="mt-8 flex gap-2 rounded-lg bg-surface-muted p-1 w-fit">
            <button
              onClick={() => setMode("filter")}
              className={`px-4 py-2 rounded-md text-sm font-medium transition-colors ${
                mode === "filter" ? "bg-surface shadow-sm" : "text-foreground-muted"
              }`}
            >
              Marka / model ile ara
            </button>
            <button
              onClick={() => setMode("similar")}
              className={`px-4 py-2 rounded-md text-sm font-medium transition-colors ${
                mode === "similar" ? "bg-surface shadow-sm" : "text-foreground-muted"
              }`}
            >
              Belirti tarif et
            </button>
          </FadeIn>

          <FadeIn delay={0.14} className="mt-6">
            {mode === "filter" ? (
              <form onSubmit={onFilterSubmit} className="grid gap-4 sm:grid-cols-3">
                <Autocomplete
                  label="Marka"
                  required
                  placeholder="Marka giriniz"
                  suggestions={TREE_BRANDS}
                  value={filterForm.brand}
                  // Marka degisince alt seviyeler temizlenir; yoksa
                  // "Peugeot 308" secip markayi BMW yapinca model kalirdi.
                  onChange={(v) =>
                    setFilterForm({ ...filterForm, brand: v, model: "", engine_code: "" })
                  }
                />
                <Autocomplete
                  label="Model"
                  required
                  placeholder={filterForm.brand ? "Model giriniz" : "Önce marka seçin"}
                  // Marka seçilmeden TÜM modelleri listelemek, kullanıcının
                  // "BMW + 308" gibi var olmayan bir çift kurmasına izin
                  // veriyordu. Alan opsiyonel olsa bile sıra korunmalı.
                  suggestions={modelsOf(filterForm.brand)}
                  disabled={!filterForm.brand}
                  value={filterForm.model}
                  onChange={(v) => setFilterForm({ ...filterForm, model: v })}
                />
                <div>
                  <Autocomplete
                    label="Motor kodu (opsiyonel)"
                    placeholder={
                      filterForm.model ? "Tüm motorlar" : "Önce model seçin"
                    }
                    suggestions={enginesOf(filterForm.brand, filterForm.model)}
                    disabled={!filterForm.model}
                    value={filterForm.engine_code}
                    onChange={(v) => setFilterForm({ ...filterForm, engine_code: v })}
                  />
                  {/* "Opsiyonel"in ne anlama geldiğini AÇIKÇA söyle: boş
                      bırakmak aramayı daraltmaz, genişletir. */}
                  <p className="mt-1 text-xs text-foreground-dim">
                    {filterForm.engine_code
                      ? "Yalnızca bu motora ait kayıtlar gösterilir."
                      : "Boş bırakırsan bu modelin tüm motorları taranır."}
                  </p>
                </div>
                <Button type="submit" loading={loading} className="sm:col-span-3">
                  <Search size={16} />
                  Ara
                </Button>
              </form>
            ) : (
              <form onSubmit={onSimilarSubmit} className="flex flex-col gap-4">
                <div className="flex flex-col gap-1.5">
                  <label className="text-sm font-medium">Belirti</label>
                  <textarea
                    required
                    rows={3}
                    placeholder="Örn. soğukken motor titreşiyor, rölantide arıza lambası yanıyor"
                    className="rounded-lg border border-border bg-surface px-3.5 py-2.5 text-sm outline-none focus:border-brand transition-colors resize-none"
                    value={similarForm.description}
                    onChange={(e) =>
                      setSimilarForm({ ...similarForm, description: e.target.value })
                    }
                  />
                </div>
                <div className="grid gap-4 sm:grid-cols-3">
                  <Autocomplete
                    label="Marka (opsiyonel)"
                    suggestions={TREE_BRANDS}
                    value={similarForm.brand}
                    onChange={(v) =>
                      setSimilarForm({
                        ...similarForm,
                        brand: v,
                        model: "",
                        engine_code: "",
                      })
                    }
                  />
                  <Autocomplete
                    label="Model (opsiyonel)"
                    placeholder={similarForm.brand ? "Model giriniz" : "Önce marka seçin"}
                    suggestions={modelsOf(similarForm.brand)}
                    disabled={!similarForm.brand}
                    value={similarForm.model}
                    onChange={(v) => setSimilarForm({ ...similarForm, model: v })}
                  />
                  <Autocomplete
                    label="Motor kodu (opsiyonel)"
                    placeholder={
                      similarForm.model ? "Motor kodu giriniz" : "Önce model seçin"
                    }
                    suggestions={enginesOf(similarForm.brand, similarForm.model)}
                    disabled={!similarForm.model}
                    value={similarForm.engine_code}
                    onChange={(v) =>
                      setSimilarForm({ ...similarForm, engine_code: v })
                    }
                  />
                </div>
                <Button type="submit" loading={loading}>
                  <Sparkles size={16} />
                  Benzer ara
                </Button>
              </form>
            )}
          </FadeIn>

          {error && <p className="mt-4 text-sm text-danger">{error}</p>}

          {results && (
            <div className="mt-10">
              <p className="mb-4 text-sm text-foreground-muted">
                {results.length} kayıt bulundu
                {lastQuery && (
                  <>
                    {" — "}
                    {lastQuery.brand} {lastQuery.model}
                    {lastQuery.engine_code
                      ? ` · ${lastQuery.engine_code}`
                      : " · tüm motorlar"}
                  </>
                )}
              </p>
              {results.length === 0 ? (
                <NoDataNotice headline="Bu marka/model için kayıtlı kronik arıza bulunamadı." />
              ) : (
                <Stagger className="flex flex-col gap-4">
                  {results.map((issue) => (
                    <StaggerItem key={issue.id}>
                      <IssueCard issue={issue} />
                    </StaggerItem>
                  ))}
                </Stagger>
              )}
            </div>
          )}

          {similarResults && (
            <div className="mt-10">
              <p className="text-sm text-foreground-muted mb-4">
                {similarResults.length} benzer kayıt bulundu
              </p>
              {similarResults.length === 0 ? (
                <NoDataNotice headline="Tarif ettiğin belirtiye benzeyen bir kayıt bulunamadı." />
              ) : (
                <Stagger className="flex flex-col gap-4">
                  {similarResults.map(({ issue, similarity }) => (
                    <StaggerItem key={issue.id}>
                      <IssueCard issue={issue} similarity={similarity ?? undefined} />
                    </StaggerItem>
                  ))}
                </Stagger>
              )}
            </div>
          )}
        </div>
      </main>
      <Footer />
    </>
  );
}
