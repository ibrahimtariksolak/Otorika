"use client";

import { useState, type FormEvent } from "react";
import { Database, Search } from "lucide-react";
import { Navbar } from "@/components/Navbar";
import { Footer } from "@/components/Footer";
import { Autocomplete } from "@/components/ui/Autocomplete";
import { TREE_BRANDS, enginesOf, modelsOf } from "@/lib/car-tree";
import { NoDataNotice } from "@/components/NoDataNotice";
import { Button } from "@/components/ui/Button";
import { FadeIn, Stagger, StaggerItem } from "@/components/motion/FadeIn";
import { ConfirmationBar } from "@/components/ConfirmationBar";
import { api, ApiError } from "@/lib/api";
import type { ChronicIssue } from "@/types";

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

function IssueCard({ issue }: { issue: ChronicIssue }) {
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

/**
 * NEDEN TEK ARAMA MODU VAR
 *
 * Bu sayfada ikinci bir sekme vardı: "Belirti tarif et" (semantik arama).
 * Kaldırıldı, çünkü semantik arama yalnızca VOYAGE_API_KEY tanımlıyken
 * çalışıyor; tanımlı değilken backend 503 dönüyor. Anahtar girilmediği
 * için sekme her kullanımda hata veriyordu.
 *
 * Daha önemlisi: anahtar YOKKEN sekme çalışıyormuş gibi görünüyordu. Yedek
 * sağlayıcı SHA-256 özetinden vektör üretiyor, yani hiçbir anlamsal
 * karşılığı olmayan sayılar. Kullanıcı anlamsız bir metin yazdığında bile
 * "%2 eşleşme" ile bir kayıt dönüyor ve bu gerçek bir ölçüm sanılıyordu.
 *
 * Mobil taraftan daha önce kaldırılmıştı; burada kalması iki platformu
 * ayrıştırmıştı. `api.similarChronicIssues` duruyor -- veritabanı büyüyüp
 * gerçek bir embedding sağlayıcısı devreye girdiğinde sekme geri gelecek.
 */
export default function ChronicIssuesPage() {
  const [filterForm, setFilterForm] = useState({ brand: "", model: "", engine_code: "" });

  const [results, setResults] = useState<ChronicIssue[] | null>(null);
  const [lastQuery, setLastQuery] = useState<{
    brand: string;
    model: string;
    engine_code?: string;
  } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function onFilterSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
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
              Marka, model ve motor seç; o araçta kayıtlı bilinen kronik arızaları
              gör. Her kaydın kaynağı görünür.
            </p>
          </FadeIn>

          <FadeIn delay={0.14} className="mt-8">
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

        </div>
      </main>
      <Footer />
    </>
  );
}
