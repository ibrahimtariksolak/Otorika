"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";
import { CarFront, RotateCcw, ShieldCheck, Sparkles } from "lucide-react";
import { PublicPageShell } from "@/components/PublicPageShell";
import { VehiclePicker } from "@/components/VehiclePicker";
import { Input } from "@/components/ui/Input";
import { Textarea } from "@/components/ui/Textarea";
import { Button } from "@/components/ui/Button";
import { FadeIn } from "@/components/motion/FadeIn";
import { ScanningIndicator } from "@/components/diagnosis/ScanningIndicator";
import { DiagnosisResultView } from "@/components/diagnosis/DiagnosisResultView";
import { api, ApiError } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { withNext } from "@/lib/next-path";
import type { QuickDiagnosisResult } from "@/types";

const EMPTY = { brand: "", model: "", engine_code: "", year: "", mileage_km: "", description: "" };
type FormState = typeof EMPTY;

/** Araç ekleme formunu bu teşhisteki araçla ön-dolduran adres. */
function addVehicleHref(form: FormState): string {
  const q = new URLSearchParams();
  for (const key of ["brand", "model", "engine_code", "year", "mileage_km"] as const) {
    const value = form[key].trim();
    if (value) q.set(key, value);
  }
  return `/vehicles/new?${q.toString()}`;
}

/**
 * Garaja araç eklemeden, girişsiz teşhis.
 *
 * Teşhisi denemek için önce hesap açıp araç kaydetmek gerekiyordu; ürünün
 * en çok merak edilen özelliğinin önünde iki form vardı. Satın alma
 * öncesi rapor zaten bu deseni kullanıyor: önce değer, sonra (isteğe
 * bağlı) hesap. Hesap daveti sonucun ALTINDA, sonucu gördükten sonra.
 *
 * Sonuç kaydedilmez -- ne teşhis ne kullanıcının yazdığı metin. Bu yüzden
 * sayfadan çıkınca kaybolur ve ekranda bunu açıkça söylüyoruz.
 */
export default function QuickDiagnosisPage() {
  const { token } = useAuth();
  const [form, setForm] = useState<FormState>(EMPTY);
  // Sonuç, gönderildiği andaki araçla birlikte tutulur: kullanıcı sonucu
  // okurken formu değiştirirse davet yanlış araca işaret etmemeli.
  const [submitted, setSubmitted] = useState<FormState | null>(null);
  const [result, setResult] = useState<QuickDiagnosisResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    if (!form.brand.trim() || !form.model.trim()) {
      setError("Marka ve model gerekli.");
      return;
    }
    setError(null);
    setLoading(true);
    try {
      const data = await api.quickDiagnosis({
        brand: form.brand.trim(),
        model: form.model.trim(),
        engine_code: form.engine_code.trim() || undefined,
        year: form.year ? Number(form.year) : undefined,
        mileage_km: form.mileage_km ? Number(form.mileage_km) : undefined,
        user_description: form.description.trim(),
      });
      setSubmitted(form);
      setResult(data);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Teşhis oluşturulamadı, lütfen tekrar deneyin.");
    } finally {
      setLoading(false);
    }
  }

  function startOver() {
    setResult(null);
    setSubmitted(null);
    setForm((prev) => ({ ...prev, description: "" }));
  }

  const target = submitted ? addVehicleHref(submitted) : "/vehicles/new";
  const garageHref = token ? target : withNext("/register", target);

  return (
    <PublicPageShell>
      <div className="mx-auto max-w-2xl px-6 py-12">
        <FadeIn>
          <span className="inline-flex items-center gap-1.5 text-xs font-medium text-brand bg-brand/10 border border-brand/20 px-3 py-1 rounded-full">
            <Sparkles size={13} />
            Hesap gerekmez
          </span>
          <h1 className="font-display mt-5 text-3xl font-semibold tracking-tight">Hızlı teşhis</h1>
          <p className="mt-3 text-foreground-muted leading-relaxed">
            Aracını seç, yaşadığın belirtiyi tarif et; kronik arıza veritabanıyla
            karşılaştırılmış bir ön teşhis al. Garajına araç eklemen gerekmez.
          </p>
        </FadeIn>

        {loading && (
          <FadeIn className="card mt-8 p-6">
            <ScanningIndicator />
          </FadeIn>
        )}

        {!loading && !result && (
          <FadeIn delay={0.08}>
            <form onSubmit={onSubmit} className="card mt-8 flex flex-col gap-4 p-6">
              <VehiclePicker
                value={{
                  brand: form.brand,
                  model: form.model,
                  engine_code: form.engine_code,
                  year: form.year,
                }}
                onChange={(v) => setForm({ ...form, ...v })}
              />
              <Input
                label="Kilometre (opsiyonel)"
                type="number"
                min={0}
                max={3000000}
                placeholder="ör. 120000"
                value={form.mileage_km}
                onChange={(e) => setForm({ ...form, mileage_km: e.target.value })}
              />
              <Textarea
                label="Belirti"
                name="user_description"
                required
                minLength={10}
                maxLength={5000}
                showCount
                rows={5}
                placeholder="Örn. soğuk havada motor titriyor, rölantide arıza lambası yanıp sönüyor, hızlanırken gecikme oluyor..."
                value={form.description}
                onChange={(e) => setForm({ ...form, description: e.target.value })}
              />
              {error && <p className="text-sm text-danger">{error}</p>}
              <Button type="submit" className="w-full">
                <Sparkles size={16} />
                Teşhis al
              </Button>
              <p className="flex items-start gap-1.5 text-xs leading-relaxed text-foreground-muted">
                <ShieldCheck size={13} className="mt-0.5 shrink-0" />
                Yazdığın metin kaydedilmez. Telefon, plaka, e-posta gibi bilgiler
                yapay zekâya gönderilmeden önce maskelenir.
              </p>
            </form>
          </FadeIn>
        )}

        {!loading && result && submitted && (
          <>
            <FadeIn className="card mt-8 p-5">
              <p className="text-xs font-medium text-foreground-muted">
                {[submitted.brand, submitted.model, submitted.engine_code, submitted.year]
                  .filter(Boolean)
                  .join(" · ")}
              </p>
              <p className="mt-1.5 text-sm leading-relaxed">{submitted.description}</p>
            </FadeIn>

            <DiagnosisResultView
              result={result}
              retryAction={
                <Button variant="secondary" onClick={startOver}>
                  <RotateCcw size={14} />
                  Tekrar dene
                </Button>
              }
              footerAction={
                <button
                  type="button"
                  onClick={startOver}
                  className="inline-flex items-center gap-1.5 text-sm font-medium text-brand hover:text-brand-strong transition-colors"
                >
                  <Sparkles size={14} />
                  Yeni teşhis
                </button>
              }
            />

            {result.status === "completed" && (
              <FadeIn delay={0.3} className="card mt-6 flex flex-col gap-4 p-6 sm:flex-row sm:items-center">
                <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-brand/25 to-brand/5 text-brand ring-1 ring-brand/15">
                  <CarFront size={20} />
                </span>
                <div className="flex-1">
                  <p className="font-medium">Bu aracı garajına ekle</p>
                  <p className="mt-0.5 text-sm text-foreground-muted leading-relaxed">
                    Bu sonuç kaydedilmedi; sayfadan çıkınca kaybolur. Garajına
                    eklersen teşhis geçmişin, bakım kayıtların ve aracın bilinen
                    arızaları tek yerde durur.
                  </p>
                </div>
                <Link
                  href={garageHref}
                  className="inline-flex shrink-0 items-center justify-center gap-2 rounded-lg bg-gradient-to-b from-brand-strong to-brand px-5 py-2.5 text-sm font-bold text-on-brand shadow-glow transition-all hover:shadow-glow-lg"
                >
                  {token ? "Garajına ekle" : "Ücretsiz hesap aç"}
                </Link>
              </FadeIn>
            )}
          </>
        )}
      </div>
    </PublicPageShell>
  );
}
