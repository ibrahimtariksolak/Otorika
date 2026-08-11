"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { ArrowLeft, Sparkles } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { useAuth } from "@/lib/auth-context";
import { api, ApiError } from "@/lib/api";
import { Button } from "@/components/ui/Button";
import { FadeIn } from "@/components/motion/FadeIn";
import type { Vehicle } from "@/types";

const LOADING_STEPS = [
  "Belirtiler analiz ediliyor...",
  "Kronik arıza veritabanı taranıyor...",
  "Benzer kayıtlar karşılaştırılıyor...",
  "Olası nedenler değerlendiriliyor...",
  "Teşhis hazırlanıyor...",
];

function ScanningIndicator() {
  const [stepIndex, setStepIndex] = useState(0);

  useEffect(() => {
    const interval = setInterval(() => {
      setStepIndex((i) => Math.min(i + 1, LOADING_STEPS.length - 1));
    }, 2600);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="flex flex-col items-center gap-5 py-6">
      <div className="relative flex h-16 w-16 items-center justify-center">
        <span className="absolute inset-0 rounded-full bg-brand/20 animate-ping" />
        <span className="absolute inset-2 rounded-full bg-brand/10" />
        <Sparkles size={26} className="relative text-brand" />
      </div>
      <p className="text-sm text-foreground-muted transition-opacity duration-300" key={stepIndex}>
        {LOADING_STEPS[stepIndex]}
      </p>
    </div>
  );
}

function NewDiagnosisContent() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const { token } = useAuth();
  const [vehicle, setVehicle] = useState<Vehicle | null>(null);
  const [description, setDescription] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    if (!token || !params.id) return;
    api.getVehicle(params.id, token).then(setVehicle);
  }, [token, params.id]);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    if (!token || !params.id) return;
    setError(null);
    setLoading(true);
    try {
      const result = await api.createDiagnosis(
        { vehicle_id: params.id, user_description: description },
        token
      );
      router.push(`/vehicles/${params.id}/diagnosis/${result.id}`);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Teşhis oluşturulamadı, lütfen tekrar deneyin."
      );
      setLoading(false);
    }
  }

  return (
    <main className="flex-1">
      <div className="mx-auto max-w-2xl px-6 py-12">
        <Link
          href={`/vehicles/${params.id}`}
          className="inline-flex items-center gap-1.5 text-sm text-foreground-muted hover:text-foreground transition-colors"
        >
          <ArrowLeft size={15} />
          Araç detayına dön
        </Link>

        <FadeIn delay={0.05} className="mt-5">
          <span className="inline-flex items-center gap-1.5 text-xs font-medium text-brand bg-brand/10 border border-brand/20 px-3 py-1 rounded-full">
            <Sparkles size={13} />
            AI destekli ön teşhis
          </span>
          <h1 className="font-display mt-4 text-2xl font-semibold tracking-tight">
            {vehicle ? `${vehicle.brand} ${vehicle.model} için teşhis iste` : "Teşhis iste"}
          </h1>
          <p className="mt-1.5 text-sm text-foreground-muted leading-relaxed">
            Yaşadığın belirtiyi mümkün olduğunca detaylı tarif et — ne zaman ortaya çıkıyor,
            hangi koşullarda (soğukken/sıcakken, rölantide/hızda) fark ediliyor gibi detaylar
            teşhisin isabetini artırır.
          </p>
        </FadeIn>

        <FadeIn delay={0.1} className="mt-8">
          {loading ? (
            <div className="card p-6">
              <ScanningIndicator />
            </div>
          ) : (
            <form onSubmit={onSubmit} className="flex flex-col gap-4">
              <textarea
                ref={textareaRef}
                required
                minLength={10}
                rows={6}
                placeholder="Örn. soğuk havada motor titriyor, rölantide arıza lambası yanıp sönüyor, hızlanırken gecikme oluyor..."
                className="rounded-lg border border-border bg-surface-sunken px-3.5 py-2.5 text-sm leading-relaxed shadow-[inset_0_1px_2px_rgba(0,0,0,0.3)] outline-none transition-all focus:border-brand focus:shadow-[inset_0_1px_2px_rgba(0,0,0,0.3),0_0_0_3px_rgba(0,227,160,0.15)] resize-none"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
              />
              {error && <p className="text-sm text-danger">{error}</p>}
              <Button type="submit" className="w-full">
                <Sparkles size={16} />
                AI teşhisi al
              </Button>
              <p className="text-xs text-foreground-muted text-center">
                Bu bir ön teşhistir, kesin tanı için yetkili bir servise başvurman gerekir.
              </p>
            </form>
          )}
        </FadeIn>
      </div>
    </main>
  );
}

export default function NewDiagnosisPage() {
  return (
    <NewDiagnosisContent />
  );
}
