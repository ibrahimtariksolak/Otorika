"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import {
  AlertTriangle,
  ArrowLeft,
  BadgeCheck,
  Database,
  RotateCcw,
  Sparkles,
} from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { useAuth } from "@/lib/auth-context";
import { api } from "@/lib/api";
import { FadeIn, Stagger, StaggerItem } from "@/components/motion/FadeIn";
import type { DiagnosisResult } from "@/types";

const urgencyLabel: Record<string, { text: string; className: string }> = {
  low: { text: "Düşük aciliyet", className: "bg-success/10 text-success" },
  medium: { text: "Orta aciliyet", className: "bg-accent/10 text-accent" },
  high: { text: "Yüksek aciliyet", className: "bg-danger/10 text-danger" },
  critical: { text: "Kritik aciliyet", className: "bg-danger/10 text-danger" },
};

const confidenceLabel: Record<string, { text: string; className: string }> = {
  low: { text: "Düşük güven", className: "bg-surface-muted text-foreground-muted" },
  medium: { text: "Orta güven", className: "bg-accent/10 text-accent" },
  high: { text: "Yüksek güven", className: "bg-success/10 text-success" },
};

function DiagnosisDetailContent() {
  const params = useParams<{ id: string; diagnosisId: string }>();
  const { token } = useAuth();
  const [diagnosis, setDiagnosis] = useState<DiagnosisResult | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!token || !params.diagnosisId) return;
    setLoading(true);
    api
      .getDiagnosis(params.diagnosisId, token)
      .then(setDiagnosis)
      .finally(() => setLoading(false));
  }, [token, params.diagnosisId]);

  if (loading) {
    return (
      <div className="flex-1 flex items-center justify-center py-24">
        <div className="h-6 w-6 rounded-full border-2 border-border border-t-brand animate-spin" />
      </div>
    );
  }

  if (!diagnosis) {
    return (
      <div className="mx-auto max-w-2xl px-6 py-24 text-center">
        <p className="text-foreground-muted">Teşhis kaydı bulunamadı.</p>
      </div>
    );
  }

  const urgency = diagnosis.urgency_level ? urgencyLabel[diagnosis.urgency_level] : null;
  const confidence = diagnosis.confidence ? confidenceLabel[diagnosis.confidence] : null;
  const hasCost = diagnosis.estimated_cost_min_try || diagnosis.estimated_cost_max_try;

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

        <FadeIn delay={0.05} className="card mt-5 p-5">
          <p className="text-xs font-medium text-foreground-muted">Belirttiğin şikayet</p>
          <p className="mt-1.5 text-sm leading-relaxed">{diagnosis.user_description}</p>
        </FadeIn>

        {diagnosis.status === "failed" && (
          <FadeIn delay={0.1} className="mt-6 rounded-2xl border border-danger/30 bg-danger/5 p-6 text-center shadow-sm">
            <AlertTriangle size={22} className="mx-auto text-danger" />
            <p className="mt-3 font-medium">Teşhis oluşturulamadı</p>
            <p className="mt-1.5 text-sm text-foreground-muted">
              AI servisine ulaşılamadı ya da geçerli bir yanıt alınamadı. Lütfen tekrar dene.
            </p>
            <Link
              href={`/vehicles/${params.id}/diagnosis/new`}
              className="mt-4 inline-flex items-center gap-1.5 text-sm font-medium text-brand hover:text-brand-strong transition-colors"
            >
              <RotateCcw size={14} />
              Tekrar dene
            </Link>
          </FadeIn>
        )}

        {diagnosis.status === "pending" && (
          <FadeIn delay={0.1} className="card mt-6 p-6 text-center">
            <div className="h-6 w-6 mx-auto rounded-full border-2 border-border border-t-brand animate-spin" />
            <p className="mt-3 text-sm text-foreground-muted">Teşhis hâlâ işleniyor...</p>
          </FadeIn>
        )}

        {diagnosis.status === "completed" && (
          <>
            <FadeIn
              delay={0.1}
              className="mt-6 rounded-2xl bg-gradient-to-br from-brand-strong to-brand text-on-brand p-6 shadow-glow-lg"
            >
              <div className="flex items-center gap-2 flex-wrap">
                {urgency && (
                  <span className={`text-xs font-bold px-2.5 py-1 rounded-full bg-white/15`}>
                    {urgency.text}
                  </span>
                )}
                {confidence && (
                  <span className="text-xs font-bold px-2.5 py-1 rounded-full bg-white/15">
                    {confidence.text}
                  </span>
                )}
              </div>
              <p className="mt-4 font-display text-lg font-semibold leading-relaxed">
                {diagnosis.llm_diagnosis}
              </p>
            </FadeIn>

            {diagnosis.probable_causes && diagnosis.probable_causes.length > 0 && (
              <FadeIn delay={0.14} className="mt-6">
                <h2 className="font-display text-sm font-semibold">Olası nedenler</h2>
                <Stagger className="mt-3 flex flex-col gap-2">
                  {diagnosis.probable_causes.map((cause, i) => (
                    <StaggerItem key={i}>
                      <div className="flex items-start gap-2.5 rounded-xl border border-border bg-surface px-4 py-3 shadow-sm">
                        <span className="mt-0.5 shrink-0 h-5 w-5 rounded-full bg-brand/10 text-brand text-xs font-medium flex items-center justify-center">
                          {i + 1}
                        </span>
                        <p className="text-sm leading-relaxed">{cause}</p>
                      </div>
                    </StaggerItem>
                  ))}
                </Stagger>
              </FadeIn>
            )}

            {hasCost && (
              <FadeIn delay={0.18} className="card mt-6 p-5">
                <p className="text-xs font-medium text-foreground-muted">Tahmini onarım maliyeti</p>
                <p className="font-display mt-1.5 text-xl font-semibold tabular-nums">
                  {diagnosis.estimated_cost_min_try?.toLocaleString("tr-TR")} —{" "}
                  {diagnosis.estimated_cost_max_try?.toLocaleString("tr-TR")} TL
                </p>
              </FadeIn>
            )}

            {diagnosis.matched_chronic_issue && (
              <FadeIn
                delay={0.22}
                className="mt-6 rounded-2xl border-2 border-brand/30 bg-brand/5 p-5 shadow-[0_0_0_1px_rgba(0,227,160,0.06),0_8px_24px_-8px_rgba(0,227,160,0.2)]"
              >
                <div className="flex items-center gap-1.5 text-xs font-medium text-brand">
                  <Database size={14} />
                  Kronik arıza veritabanı eşleşmesi
                </div>
                <p className="mt-2 flex items-center gap-1.5 font-medium">
                  <BadgeCheck size={16} className="text-brand shrink-0" />
                  {diagnosis.matched_chronic_issue.title}
                </p>
                <p className="mt-2 text-sm text-foreground-muted leading-relaxed">
                  <span className="font-medium text-foreground">Bilinen neden: </span>
                  {diagnosis.matched_chronic_issue.probable_cause}
                </p>
                <p className="mt-3 text-xs text-foreground-muted">
                  Bu teşhis, aynı marka/model için daha önce doğrulanmış bir kronik arıza
                  kaydına dayanıyor — bu yüzden güven seviyesi daha yüksek.
                </p>
              </FadeIn>
            )}

            <FadeIn delay={0.26} className="mt-8 flex items-center justify-between gap-4">
              <p className="text-xs text-foreground-muted leading-relaxed">
                Bu bir ön teşhistir, kesin tanı için yetkili bir servisin fiziksel kontrolü
                gerekir.
              </p>
              <Link
                href={`/vehicles/${params.id}/diagnosis/new`}
                className="shrink-0 inline-flex items-center gap-1.5 text-sm font-medium text-brand hover:text-brand-strong transition-colors"
              >
                <Sparkles size={14} />
                Yeni teşhis
              </Link>
            </FadeIn>
          </>
        )}
      </div>
    </main>
  );
}

export default function DiagnosisDetailPage() {
  return (
    <DiagnosisDetailContent />
  );
}
