import type { ReactNode } from "react";
import { AlertTriangle, BadgeCheck, Database } from "lucide-react";
import { FadeIn, Stagger, StaggerItem } from "@/components/motion/FadeIn";
import type { DiagnosisView } from "@/types";

const urgencyLabel: Record<string, string> = {
  low: "Düşük aciliyet",
  medium: "Orta aciliyet",
  high: "Yüksek aciliyet",
  critical: "Kritik aciliyet",
};

const confidenceLabel: Record<string, string> = {
  low: "Düşük güven",
  medium: "Orta güven",
  high: "Yüksek güven",
};

/**
 * Teşhis sonucunun TEK görünümü.
 *
 * Kayıtlı teşhis sayfası ile hızlı (kayıtsız) teşhis aynı sonucu
 * gösteriyor; iki kopya olsaydı "bu bir ön teşhistir" uyarısı ya da
 * kronik arıza eşleşmesinin açıklaması birinde güncellenip diğerinde
 * unutulurdu (NoDataNotice'ın tek bileşen olma gerekçesiyle aynı).
 *
 * Eylemler (tekrar dene / yeni teşhis) çağırana bırakıldı: kayıtlı
 * akışta bunlar bağlantı, hızlı akışta formu sıfırlayan bir düğme.
 */
export function DiagnosisResultView({
  result,
  retryAction,
  footerAction,
}: {
  result: DiagnosisView;
  retryAction: ReactNode;
  footerAction: ReactNode;
}) {
  if (result.status === "failed") {
    return (
      <FadeIn
        delay={0.1}
        className="mt-6 rounded-2xl border border-danger/30 bg-danger/5 p-6 text-center shadow-sm"
      >
        <AlertTriangle size={22} className="mx-auto text-danger" />
        <p className="mt-3 font-medium">Teşhis oluşturulamadı</p>
        <p className="mt-1.5 text-sm text-foreground-muted">
          AI servisine ulaşılamadı ya da geçerli bir yanıt alınamadı. Lütfen tekrar dene.
        </p>
        <div className="mt-4 flex justify-center">{retryAction}</div>
      </FadeIn>
    );
  }

  if (result.status === "pending") {
    return (
      <FadeIn delay={0.1} className="card mt-6 p-6 text-center">
        <div className="h-6 w-6 mx-auto rounded-full border-2 border-border border-t-brand animate-spin" />
        <p className="mt-3 text-sm text-foreground-muted">Teşhis hâlâ işleniyor...</p>
      </FadeIn>
    );
  }

  const urgency = result.urgency_level ? urgencyLabel[result.urgency_level] : null;
  const confidence = result.confidence ? confidenceLabel[result.confidence] : null;
  const hasCost = result.estimated_cost_min_try || result.estimated_cost_max_try;

  return (
    <>
      <FadeIn
        delay={0.1}
        className="mt-6 rounded-2xl bg-gradient-to-br from-brand-strong to-brand text-on-brand p-6 shadow-glow-lg"
      >
        <div className="flex items-center gap-2 flex-wrap">
          {urgency && (
            <span className="text-xs font-bold px-2.5 py-1 rounded-full bg-white/15">{urgency}</span>
          )}
          {confidence && (
            <span className="text-xs font-bold px-2.5 py-1 rounded-full bg-white/15">
              {confidence}
            </span>
          )}
        </div>
        <p className="mt-4 font-display text-lg font-semibold leading-relaxed">
          {result.llm_diagnosis}
        </p>
      </FadeIn>

      {result.probable_causes && result.probable_causes.length > 0 && (
        <FadeIn delay={0.14} className="mt-6">
          <h2 className="font-display text-sm font-semibold">Olası nedenler</h2>
          <Stagger className="mt-3 flex flex-col gap-2">
            {result.probable_causes.map((cause, i) => (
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
            {result.estimated_cost_min_try?.toLocaleString("tr-TR")} —{" "}
            {result.estimated_cost_max_try?.toLocaleString("tr-TR")} TL
          </p>
        </FadeIn>
      )}

      {result.matched_chronic_issue && (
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
            {result.matched_chronic_issue.title}
          </p>
          <p className="mt-2 text-sm text-foreground-muted leading-relaxed">
            <span className="font-medium text-foreground">Bilinen neden: </span>
            {result.matched_chronic_issue.probable_cause}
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
        <div className="shrink-0">{footerAction}</div>
      </FadeIn>
    </>
  );
}
