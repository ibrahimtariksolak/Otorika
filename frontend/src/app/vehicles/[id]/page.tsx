"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { ArrowRight, HeartPulse, Stethoscope, Wrench } from "lucide-react";
import { AuthGuard } from "@/components/AuthGuard";
import { DashboardNav } from "@/components/DashboardNav";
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

function ScoreRing({ score }: { score: number }) {
  const circumference = 2 * Math.PI * 26;
  const offset = circumference - (score / 100) * circumference;
  const color = score >= 70 ? "var(--success)" : score >= 40 ? "var(--accent)" : "var(--danger)";
  return (
    <svg width="64" height="64" viewBox="0 0 64 64">
      <circle cx="32" cy="32" r="26" fill="none" stroke="var(--border)" strokeWidth="5" />
      <circle
        cx="32"
        cy="32"
        r="26"
        fill="none"
        stroke={color}
        strokeWidth="5"
        strokeLinecap="round"
        strokeDasharray={circumference}
        strokeDashoffset={offset}
        transform="rotate(-90 32 32)"
      />
      <text x="32" y="37" textAnchor="middle" fontSize="16" fontWeight="500" fill="var(--foreground)">
        {score}
      </text>
    </svg>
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
      <div className="flex-1 flex items-center justify-center py-24">
        <div className="h-6 w-6 rounded-full border-2 border-border border-t-brand animate-spin" />
      </div>
    );
  }

  return (
    <main className="flex-1">
      <div className="mx-auto max-w-3xl px-6 py-12">
        <FadeIn className="flex items-start justify-between gap-6 rounded-2xl border border-border bg-surface p-6">
          <div>
            <h1 className="text-2xl font-semibold tracking-tight">
              {vehicle.brand} {vehicle.model}
            </h1>
            <p className="mt-1.5 text-sm text-foreground-muted">
              {vehicle.year} · {vehicle.mileage_km.toLocaleString("tr-TR")} km
              {vehicle.engine_code ? ` · ${vehicle.engine_code}` : ""}
              {vehicle.plate ? ` · ${vehicle.plate}` : ""}
            </p>
          </div>
          {passport && (
            <div className="flex flex-col items-center gap-1 shrink-0">
              <ScoreRing score={passport.score} />
              <span className="flex items-center gap-1 text-xs text-foreground-muted">
                <HeartPulse size={12} />
                Sağlık skoru
              </span>
            </div>
          )}
        </FadeIn>

        <FadeIn delay={0.08} className="mt-6">
          <Link
            href={`/vehicles/${vehicle.id}/diagnosis/new`}
            className="group flex items-center justify-between rounded-2xl bg-brand text-white px-6 py-5 hover:bg-brand-strong transition-colors"
          >
            <div className="flex items-center gap-3">
              <Stethoscope size={20} />
              <div>
                <p className="font-medium">Yeni teşhis iste</p>
                <p className="text-sm text-white/80">Arıza belirtini tarif et, AI teşhisi al</p>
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
    </main>
  );
}

export default function VehicleDetailPage() {
  return (
    <AuthGuard>
      <DashboardNav />
      <VehicleDetailContent />
    </AuthGuard>
  );
}
