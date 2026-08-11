"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, BarChart3, Inbox } from "lucide-react";
import { FadeIn } from "@/components/motion/FadeIn";
import { api, ApiError } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import type { AdminStats, TopQueriedVehicle } from "@/types";

export default function AdminOverviewPage() {
  const { token } = useAuth();
  const [stats, setStats] = useState<AdminStats | null>(null);
  const [topVehicles, setTopVehicles] = useState<TopQueriedVehicle[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!token) return;
    Promise.all([api.adminStats(token), api.adminTopVehicles(token)])
      .then(([s, top]) => {
        setStats(s);
        setTopVehicles(top);
      })
      .catch((err) =>
        setError(err instanceof ApiError ? err.message : "Veriler yüklenemedi.")
      );
  }, [token]);

  return (
    <main className="flex-1">
      <div className="mx-auto max-w-5xl px-6 py-10">
        <FadeIn>
          <h1 className="font-display text-2xl font-semibold tracking-tight">Genel bakış</h1>
          <p className="mt-1.5 text-sm text-foreground-muted">
            Platformun anlık durumu ve veri stratejisi için sinyaller.
          </p>
        </FadeIn>

        {error && <p className="mt-6 text-sm text-danger">{error}</p>}

        {stats && (
          <>
            {stats.pending_report_count > 0 && (
              <FadeIn delay={0.04}>
                <Link
                  href="/admin/moderation"
                  className="group mt-8 flex items-center justify-between gap-4 rounded-2xl border border-accent/40 bg-accent/5 px-6 py-5 shadow-sm transition-all hover:border-accent hover:shadow-md"
                >
                  <div className="flex items-center gap-3">
                    <span className="flex h-10 w-10 items-center justify-center rounded-lg bg-accent/12 text-accent">
                      <Inbox size={19} />
                    </span>
                    <div>
                      <p className="font-medium">
                        {stats.pending_report_count} bildirim moderasyon bekliyor
                      </p>
                      <p className="text-sm text-foreground-muted">
                        Onaylanan bildirimler kronik arıza veritabanına eklenir
                      </p>
                    </div>
                  </div>
                  <ArrowRight
                    size={18}
                    className="text-accent transition-transform group-hover:translate-x-1"
                  />
                </Link>
              </FadeIn>
            )}

            <FadeIn delay={0.08}>
              <section className="mt-8">
                <h2 className="text-sm font-medium text-foreground-muted">İçerik</h2>
                <div className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-4">
                  <StatCard label="Kronik arıza" value={stats.chronic_issue_count} />
                  <StatCard
                    label="Onaylanan bildirim"
                    value={stats.approved_report_count}
                  />
                  <StatCard
                    label="Reddedilen bildirim"
                    value={stats.rejected_report_count}
                  />
                  <StatCard label="Topluluk oyu" value={stats.confirmation_count} />
                </div>
              </section>
            </FadeIn>

            <FadeIn delay={0.12}>
              <section className="mt-8">
                <h2 className="text-sm font-medium text-foreground-muted">Kullanım</h2>
                <div className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-4">
                  <StatCard label="Kullanıcı" value={stats.user_count} />
                  <StatCard label="Araç" value={stats.vehicle_count} />
                  <StatCard label="Teşhis" value={stats.diagnosis_count} />
                  <StatCard label="Rapor sorgusu" value={stats.report_query_count} />
                </div>
              </section>
            </FadeIn>
          </>
        )}

        {topVehicles.length > 0 && (
          <FadeIn delay={0.16}>
            <section className="mt-10">
              <h2 className="inline-flex items-center gap-2 font-medium">
                <BarChart3 size={17} className="text-brand" />
                En çok sorgulanan araçlar
              </h2>
              <p className="mt-1 text-sm leading-relaxed text-foreground-muted">
                Çok sorgulanan ama az kaydı olan araçlar, veritabanında öncelikli
                doldurulması gereken boşluklardır.
              </p>
              <div className="mt-4 overflow-hidden rounded-2xl border border-border shadow-sm">
                {topVehicles.map((v, i) => (
                  <div
                    key={`${v.brand}-${v.model}`}
                    className={`flex items-center justify-between px-5 py-3 ${
                      i % 2 === 0 ? "bg-surface" : "bg-surface-muted"
                    }`}
                  >
                    <span className="text-sm">
                      {v.brand} {v.model}
                    </span>
                    <span className="text-sm font-semibold tabular-nums">
                      {v.query_count}
                    </span>
                  </div>
                ))}
              </div>
            </section>
          </FadeIn>
        )}
      </div>
    </main>
  );
}

function StatCard({ label, value }: { label: string; value: number }) {
  return (
    <div className="card p-4">
      <p className="font-display text-xl font-bold tabular-nums">{value}</p>
      <p className="mt-0.5 text-xs text-foreground-muted">{label}</p>
    </div>
  );
}
