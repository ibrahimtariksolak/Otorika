"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { ArrowLeft, RotateCcw, Sparkles } from "lucide-react";
import { useAuth } from "@/lib/auth-context";
import { api } from "@/lib/api";
import { FadeIn } from "@/components/motion/FadeIn";
import { DiagnosisResultView } from "@/components/diagnosis/DiagnosisResultView";
import type { DiagnosisResult } from "@/types";

export default function DiagnosisDetailPage() {
  const params = useParams<{ id: string; diagnosisId: string }>();
  const { token } = useAuth();
  // Yüklenme durumu ayrı bir state değil, hangi kaydın yüklendiğinden
  // türetiliyor: effect içinde senkron setLoading(true), gereksiz bir
  // kademeli render'a yol açıyordu (react-hooks/set-state-in-effect).
  const [loaded, setLoaded] = useState<{ id: string; data: DiagnosisResult | null } | null>(
    null
  );

  useEffect(() => {
    if (!token || !params.diagnosisId) return;
    const id = params.diagnosisId;
    api
      .getDiagnosis(id, token)
      .then((data) => setLoaded({ id, data }))
      .catch(() => setLoaded({ id, data: null }));
  }, [token, params.diagnosisId]);

  if (!loaded || loaded.id !== params.diagnosisId) {
    return (
      <div className="flex-1 flex items-center justify-center py-24">
        <div className="h-6 w-6 rounded-full border-2 border-border border-t-brand animate-spin" />
      </div>
    );
  }

  const diagnosis = loaded.data;
  if (!diagnosis) {
    return (
      <div className="mx-auto max-w-2xl px-6 py-24 text-center">
        <p className="text-foreground-muted">Teşhis kaydı bulunamadı.</p>
      </div>
    );
  }

  const newHref = `/vehicles/${params.id}/diagnosis/new`;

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

        <DiagnosisResultView
          result={diagnosis}
          retryAction={
            <Link
              href={newHref}
              className="inline-flex items-center gap-1.5 text-sm font-medium text-brand hover:text-brand-strong transition-colors"
            >
              <RotateCcw size={14} />
              Tekrar dene
            </Link>
          }
          footerAction={
            <Link
              href={newHref}
              className="inline-flex items-center gap-1.5 text-sm font-medium text-brand hover:text-brand-strong transition-colors"
            >
              <Sparkles size={14} />
              Yeni teşhis
            </Link>
          }
        />
      </div>
    </main>
  );
}
