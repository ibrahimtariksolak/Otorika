"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { ArrowRight, HeartPulse, Stethoscope, Wrench } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { useAuth } from "@/lib/auth-context";
import { api } from "@/lib/api";
import type { DiagnosisResult, HealthPassport, Vehicle } from "@/types";
import { FadeIn, Stagger, StaggerItem } from "@/components/motion/FadeIn";

const urgencyLabel: Record<string, { text: string; className: string }> = {
  low: { text: "Düşük", className: "bg-success/10 text-success" },
  medium: { text: "Orta", className: "bg-accent/10 text-accent" },
  high: { text: "Yüksek", className: "bg-danger/10 text-danger" },
  critical: { text: "Kritik", className: "bg-danger/10 text-danger" },
};

/**
 * Sağlık puanı halkası. Tasarımdaki ölçüler: 118px çap, 11px kalınlık,
 * sayı Space Grotesk ve altında "/ 100" etiketi.
 */
function ScoreRing({ score }: { score: number }) {
  const radius = 46;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (Math.min(100, Math.max(0, score)) / 100) * circumference;
  const color =
    score >= 70 ? "var(--success)" : score >= 40 ? "var(--accent)" : "var(--danger)";

  return (
    <div className="relative shrink-0" style={{ width: 110, height: 110 }}>
      <svg width="110" height="110" viewBox="0 0 110 110" className="-rotate-90">
        <circle
          cx="55"
          cy="55"
          r={radius}
          fill="none"
          stroke="var(--border-strong)"
          strokeWidth="10"
        />
        <circle
          cx="55"
          cy="55"
          r={radius}
          fill="none"
          stroke={color}
          strokeWidth="10"
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="font-display text-[34px] font-semibold leading-none tracking-[-1px]">
          {score}
        </span>
        <span className="mt-1 text-[10px] tracking-[0.14em] text-foreground-dim">
          / 100
        </span>
      </div>
    </div>
  );
}

function VehicleDetailContent() {
  const params = useParams<{ id: string }>();
  const { token } = useAuth();
  const [vehicle, setVehicle] = useState<Vehicle | null>(null);
  const [passport, setPassport] = useState<HealthPassport | null>(null);
  const [diagnoses, setDiagnoses] = useState<DiagnosisResult[]>([]);

  useEffect(() => {
    if (!token || !params.id) return;
    api.getVehicle(params.id, token).then(setVehicle);
    api.getHealthPassport(params.id, token).catch(() => null).then((p) => p && setPassport(p));
    api.listDiagnoses(params.id, token).then(setDiagnoses);
  }, [token, params.id]);

  if (!vehicle) {
    return (
      <AppShell>
        <div className="flex items-center justify-center py-24">
          <div className="h-6 w-6 animate-spin rounded-full border-2 border-border border-t-brand" />
        </div>
      </AppShell>
    );
  }

  return (
    <AppShell
      title={`${vehicle.brand} ${vehicle.model}`}
      subtitle={[
        `${vehicle.year}`,
        `${vehicle.mileage_km.toLocaleString("tr-TR")} km`,
        vehicle.engine_code,
        vehicle.plate,
      ]
        .filter(Boolean)
        .join(" · ")}
    >
      <div className="max-w-3xl">
        {passport && (
          <FadeIn className="flex items-center gap-6 rounded-[22px] border border-border bg-surface p-6">
            <ScoreRing score={passport.score} />
            <div>
              <p className="overline">Sağlık puanı</p>
              <p className="mt-1.5 font-display text-xl font-semibold text-brand">
                {passport.score >= 70
                  ? "İyi durumda"
                  : passport.score >= 40
                    ? "Takip gerekiyor"
                    : "Dikkat gerekiyor"}
              </p>
              <p className="mt-1 flex items-center gap-1.5 text-[12.5px] text-foreground-muted">
                <HeartPulse size={13} />
                Teşhis geçmişinden hesaplanır
              </p>
            </div>
          </FadeIn>
        )}

        <FadeIn delay={0.08} className={passport ? "mt-6" : ""}>
          <Link
            href={`/vehicles/${vehicle.id}/diagnosis/new`}
            className="group flex items-center justify-between rounded-2xl bg-brand text-on-brand px-6 py-5 hover:bg-brand-strong transition-colors"
          >
            <div className="flex items-center gap-3">
              <Stethoscope size={20} />
              <div>
                <p className="font-medium">Yeni teşhis iste</p>
                <p className="text-sm text-on-brand/70">Arıza belirtini tarif et, AI teşhisi al</p>
              </div>
            </div>
            <ArrowRight size={18} className="transition-transform group-hover:translate-x-1" />
          </Link>
        </FadeIn>

        {/* Bakım günlüğü: teşhis tek seferlik, bakım kaydı süreklidir —
            kullanıcıyı uygulamaya geri getiren asıl giriş noktası bu. */}
        <FadeIn delay={0.12} className="mt-3">
          <Link
            href={`/vehicles/${vehicle.id}/maintenance`}
            className="group flex items-center justify-between rounded-2xl border border-border bg-surface px-6 py-4 hover:border-brand transition-colors"
          >
            <div className="flex items-center gap-3">
              <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-brand/10 text-brand">
                <Wrench size={17} />
              </span>
              <div>
                <p className="font-medium">Bakım geçmişi</p>
                <p className="text-sm text-foreground-muted">
                  Yapılan bakımları ve masrafları kaydet
                </p>
              </div>
            </div>
            <ArrowRight
              size={18}
              className="text-foreground-muted transition-transform group-hover:translate-x-1"
            />
          </Link>
        </FadeIn>

        <div className="mt-10">
          <h2 className="font-medium">Teşhis geçmişi</h2>

          {diagnoses.length === 0 ? (
            <p className="mt-3 text-sm text-foreground-muted">
              Henüz bir teşhis kaydı yok.
            </p>
          ) : (
            <Stagger className="mt-4 flex flex-col gap-3">
              {diagnoses.map((d) => (
                <StaggerItem key={d.id}>
                  <Link
                    href={`/vehicles/${vehicle.id}/diagnosis/${d.id}`}
                    className="block rounded-xl border border-border bg-surface p-4 hover:border-brand transition-colors"
                  >
                    <div className="flex items-center justify-between gap-4">
                      <p className="text-sm line-clamp-1">{d.user_description}</p>
                      {d.urgency_level && urgencyLabel[d.urgency_level] && (
                        <span
                          className={`shrink-0 text-xs font-medium px-2 py-1 rounded-full ${urgencyLabel[d.urgency_level].className}`}
                        >
                          {urgencyLabel[d.urgency_level].text}
                        </span>
                      )}
                    </div>
                    {d.llm_diagnosis && (
                      <p className="mt-1.5 text-sm text-foreground-muted line-clamp-1">
                        {d.llm_diagnosis}
                      </p>
                    )}
                  </Link>
                </StaggerItem>
              ))}
            </Stagger>
          )}
        </div>
      </div>
    </AppShell>
  );
}

export default function VehicleDetailPage() {
  return (
    <VehicleDetailContent />
  );
}
