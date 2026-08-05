"use client";

import { useState, type FormEvent } from "react";
import { ChevronRight, Info, ScanLine, Search } from "lucide-react";
import { Navbar } from "@/components/Navbar";
import { Footer } from "@/components/Footer";
import { Input } from "@/components/ui/Input";
import { Button } from "@/components/ui/Button";
import { Autocomplete } from "@/components/ui/Autocomplete";
import { FadeIn } from "@/components/motion/FadeIn";
import { api, ApiError } from "@/lib/api";
import { TREE_BRANDS, modelsOf } from "@/lib/car-tree";
import type { DtcResult } from "@/types";

const URGENCY_META: Record<string, { label: string; className: string }> = {
  low: { label: "Düşük aciliyet", className: "bg-success/10 text-success" },
  medium: { label: "Orta aciliyet", className: "bg-accent/10 text-accent" },
  high: { label: "Yüksek aciliyet", className: "bg-danger/10 text-danger" },
};

export default function DtcPage() {
  const [code, setCode] = useState("");
  const [brand, setBrand] = useState("");
  const [model, setModel] = useState("");
  const [result, setResult] = useState<DtcResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    if (!code.trim()) {
      setError("Arıza kodunu gir (ör. P0299).");
      return;
    }
    setError(null);
    setLoading(true);
    try {
      const data = await api.lookupDtc({
        code: code.trim(),
        brand: brand.trim() || undefined,
        model: model.trim() || undefined,
      });
      setResult(data);
    } catch (err) {
      setResult(null);
      setError(err instanceof ApiError ? err.message : "Kod çözümlenemedi.");
    } finally {
      setLoading(false);
    }
  }

  const urgency = result ? (URGENCY_META[result.urgency] ?? URGENCY_META.medium) : null;

  return (
    <>
      <Navbar />
      <main className="flex-1">
        <div className="mx-auto max-w-3xl px-6 py-12">
          <FadeIn>
            <h1 className="text-3xl font-semibold tracking-tight">Arıza kodu sorgula</h1>
            <p className="mt-2 leading-relaxed text-foreground-muted">
              OBD cihazının okuduğu arıza kodunu gir; ne anlama geldiğini, olası
              nedenlerini ve aciliyetini gör. Marka/model de girersen o araçta bilinen
              kronik arızalarla eşleştirilir.
            </p>
          </FadeIn>

          <FadeIn delay={0.08}>
            <form
              onSubmit={onSubmit}
              className="mt-8 rounded-2xl border border-border bg-surface p-6"
            >
              <Input
                label="Arıza kodu"
                placeholder="P0299"
                value={code}
                onChange={(e) => setCode(e.target.value.toUpperCase())}
                className="font-mono tracking-wider"
              />
              <div className="mt-4 grid gap-4 sm:grid-cols-2">
                <Autocomplete
                  label="Marka (opsiyonel)"
                  placeholder="Marka giriniz"
                  suggestions={TREE_BRANDS}
                  value={brand}
                  // Marka degisince model temizlenir; yoksa "BMW + 308"
                  // gibi var olmayan bir cift kalirdi.
                  onChange={(v) => {
                    setBrand(v);
                    setModel("");
                  }}
                />
                <Autocomplete
                  label="Model (opsiyonel)"
                  placeholder={brand ? "Model giriniz" : "Önce marka seçin"}
                  suggestions={modelsOf(brand)}
                  disabled={!brand}
                  value={model}
                  onChange={setModel}
                />
              </div>

              {error && <p className="mt-4 text-sm text-danger">{error}</p>}

              <Button type="submit" loading={loading} className="mt-5 w-full">
                <Search size={16} />
                Kodu çöz
              </Button>
            </form>
          </FadeIn>

          {result && (
            <div className="mt-10 flex flex-col gap-4">
              <FadeIn>
                <div className="rounded-2xl border border-border bg-surface p-6">
                  <div className="flex flex-wrap items-start gap-4">
                    <span className="rounded-lg bg-brand/10 px-3.5 py-2 font-mono text-base font-bold tracking-wider text-brand">
                      {result.code}
                    </span>
                    <div className="min-w-0 flex-1">
                      <h2 className="font-medium">{result.title}</h2>
                      <div className="mt-1.5 flex flex-wrap gap-1.5">
                        {urgency && (
                          <span
                            className={`rounded-full px-2 py-0.5 text-xs font-semibold ${urgency.className}`}
                          >
                            {urgency.label}
                          </span>
                        )}
                        <span className="rounded-full bg-surface-muted px-2 py-0.5 text-xs font-semibold text-foreground-muted">
                          {result.is_generic ? "Jenerik kod" : "Üreticiye özel"}
                        </span>
                      </div>
                    </div>
                  </div>

                  <p className="mt-4 text-sm leading-relaxed">{result.description}</p>

                  <dl className="mt-4 text-xs leading-relaxed text-foreground-muted">
                    <div className="flex gap-2">
                      <dt className="font-medium">Sistem:</dt>
                      <dd>{result.system_label}</dd>
                    </div>
                    <div className="flex gap-2">
                      <dt className="font-medium">Alt sistem:</dt>
                      <dd>{result.subsystem_label}</dd>
                    </div>
                  </dl>

                  {/* Kodun sözlükte olup olmadığını açıkça söylüyoruz: yapısal
                      bir çıkarımı kesin bilgi gibi sunmak kullanıcıyı yanıltır. */}
                  {!result.is_known && (
                    <div className="mt-4 flex gap-2 rounded-lg bg-accent/10 px-3 py-2.5">
                      <Info size={15} className="mt-0.5 shrink-0 text-accent" />
                      <p className="text-xs leading-relaxed text-foreground-muted">
                        Bu kodun ayrıntılı açıklaması sözlüğümüzde yok. Yukarıdaki bilgi,
                        kodun standart yapısından çıkarıldı — kesin anlamı için markanın
                        servis dokümanına bakılmalı.
                      </p>
                    </div>
                  )}
                </div>
              </FadeIn>

              {result.common_causes.length > 0 && (
                <FadeIn>
                  <div className="rounded-2xl border border-border bg-surface p-6">
                    <h3 className="font-medium">Yaygın nedenler</h3>
                    <ul className="mt-4 flex flex-col gap-2.5">
                      {result.common_causes.map((cause) => (
                        <li key={cause} className="flex gap-2">
                          <ChevronRight
                            size={16}
                            className="mt-0.5 shrink-0 text-foreground-muted"
                          />
                          <span className="text-sm leading-relaxed">{cause}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                </FadeIn>
              )}

              {result.related_issues.length > 0 && (
                <FadeIn>
                  <div className="rounded-2xl border border-border bg-surface p-6">
                    <div className="flex items-start gap-3">
                      <ScanLine size={18} className="mt-0.5 text-brand" />
                      <div>
                        <h3 className="font-medium">
                          Bu araçta ilgili kronik arıza kayıtları
                        </h3>
                        <p className="text-sm text-foreground-muted">
                          Kodun anlamıyla semantik olarak eşleşen kayıtlar
                        </p>
                      </div>
                    </div>
                    <div className="mt-5 flex flex-col gap-4">
                      {result.related_issues.map((match) => (
                        <div key={match.issue.id}>
                          <div className="flex items-baseline justify-between gap-3">
                            <p className="text-sm font-medium">{match.issue.title}</p>
                            {match.similarity != null && (
                              <span className="shrink-0 text-xs font-bold text-brand">
                                %{Math.round(match.similarity * 100)}
                              </span>
                            )}
                          </div>
                          <p className="mt-0.5 text-sm leading-relaxed text-foreground-muted">
                            {match.issue.symptom}
                          </p>
                        </div>
                      ))}
                    </div>
                  </div>
                </FadeIn>
              )}
            </div>
          )}
        </div>
      </main>
      <Footer />
    </>
  );
}
