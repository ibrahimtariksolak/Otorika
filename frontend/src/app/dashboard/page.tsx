"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Car, Plus } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { RequireAuth } from "@/components/AuthRedirect";
import { useAuth } from "@/lib/auth-context";
import { api } from "@/lib/api";
import type { Vehicle } from "@/types";
import { Stagger, StaggerItem, FadeIn } from "@/components/motion/FadeIn";
import { HoverLift } from "@/components/motion/HoverLift";

export default function DashboardPage() {
  const { token, user } = useAuth();
  const [vehicles, setVehicles] = useState<Vehicle[] | null>(null);

  useEffect(() => {
    if (!token) return;
    api.listVehicles(token).then(setVehicles);
  }, [token]);

  const firstName = user?.full_name?.split(" ")[0] ?? "";

  return (
    <AppShell
      title={firstName ? `Merhaba, ${firstName}` : "Araçlarım"}
      subtitle="Araçlarını yönet, teşhis ve bakım geçmişini gör."
      action={
        <Link
          href="/vehicles/new"
          className="inline-flex h-[42px] items-center gap-2 rounded-xl bg-gradient-to-b from-brand-strong to-brand px-4 text-[13.5px] font-bold text-on-brand shadow-glow transition-all hover:shadow-glow-lg"
        >
          <Plus size={16} />
          Araç ekle
        </Link>
      }
    >
      {/* Yetkisiz girilirse: token yok -> araç listesi hiç istenmiyor ->
          `vehicles` sonsuza kadar null kalıyor ve kullanıcı dönen bir
          çember izliyordu. Hata yok, yönlendirme yok, yalnızca bekleme. */}
      <RequireAuth />

      {vehicles === null && (
        <div className="flex justify-center py-20">
          <div className="h-6 w-6 animate-spin rounded-full border-2 border-border border-t-brand" />
        </div>
      )}

      {vehicles && vehicles.length === 0 && (
        <FadeIn className="flex flex-col items-center rounded-[22px] border border-dashed border-border-strong bg-surface/30 py-20 text-center">
          <span className="flex h-12 w-12 items-center justify-center rounded-xl bg-gradient-to-br from-brand/25 to-brand/5 text-brand ring-1 ring-brand/15">
            <Car size={22} />
          </span>
          <h2 className="mt-4 font-display text-lg font-semibold">
            Henüz araç eklemedin
          </h2>
          <p className="mt-1.5 max-w-xs text-sm leading-relaxed text-foreground-muted">
            İlk aracını ekleyerek arıza teşhisi, bakım takibi ve sağlık skoruna
            başla.
          </p>
          <Link
            href="/vehicles/new"
            className="mt-6 inline-flex items-center gap-2 rounded-xl bg-gradient-to-b from-brand-strong to-brand px-5 py-2.5 text-sm font-bold text-on-brand shadow-glow transition-all hover:shadow-glow-lg"
          >
            <Plus size={16} />
            Araç ekle
          </Link>
        </FadeIn>
      )}

      {vehicles && vehicles.length > 0 && (
        <Stagger className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {vehicles.map((v) => (
            <StaggerItem key={v.id}>
              <Link href={`/vehicles/${v.id}`} className="block">
                <HoverLift className="card p-5">
                  <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br from-brand/25 to-brand/5 text-brand ring-1 ring-brand/15">
                    <Car size={19} />
                  </span>
                  <h3 className="mt-4 font-display text-base font-semibold">
                    {v.brand} {v.model}
                  </h3>
                  <p className="mt-1 text-[12.5px] text-foreground-dim tabular-nums">
                    {v.year} · {v.mileage_km.toLocaleString("tr-TR")} km
                    {v.engine_code ? ` · ${v.engine_code}` : ""}
                  </p>
                </HoverLift>
              </Link>
            </StaggerItem>
          ))}
        </Stagger>
      )}
    </AppShell>
  );
}
