"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Car, Plus } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { RequireAuth } from "@/components/AuthRedirect";
import { useAuth } from "@/lib/auth-context";
import { api } from "@/lib/api";
import type { Vehicle, VehicleReport } from "@/types";
import { VehicleCard, type VehicleCardStatus } from "@/components/VehicleCard";

type CardState = { status: VehicleCardStatus; report: VehicleReport | null };

export default function DashboardPage() {
  const { token, user } = useAuth();
  const [vehicles, setVehicles] = useState<Vehicle[] | null>(null);
  const [reports, setReports] = useState<Record<string, CardState>>({});

  useEffect(() => {
    if (!token) return;
    api.listVehicles(token).then(setVehicles);
  }, [token]);

  useEffect(() => {
    if (!vehicles || vehicles.length === 0) return;
    // Kartlar için başlangıç durumu render tarafında `?? "pending"`
    // varsayılanıyla zaten sağlanıyor; burada ayrıca setState çağırmak
    // gereksiz bir kademeli render'a yol açardı.

    // Token BİLEREK gönderilmiyor: bu çağrı garaj kartı için dahili bir
    // özet isteği, kullanıcının "sorgulama geçmişi"ne (report-queries)
    // yazılmamalı -- oradaki liste kullanıcının DEĞERLENDİRDİĞİ (henüz
    // almadığı) araçlar için, zaten SAHİP OLDUĞU araçlar için değil.
    Promise.allSettled(
      vehicles.map((v) =>
        api.vehicleReport({
          brand: v.brand,
          model: v.model,
          engine_code: v.engine_code ?? undefined,
          year: v.year,
          mileage_km: v.mileage_km,
        })
      )
    ).then((results) => {
      setReports((prev) => {
        const next = { ...prev };
        results.forEach((result, i) => {
          const id = vehicles[i].id;
          next[id] =
            result.status === "fulfilled"
              ? { status: "ready", report: result.value }
              : { status: "unavailable", report: null };
        });
        return next;
      });
    });
  }, [vehicles]);

  const firstName = user?.full_name?.split(" ")[0] ?? "";

  return (
    <AppShell
      title={firstName ? `Merhaba, ${firstName}` : "Araçlarım"}
      subtitle="Araçlarını yönet, teşhis ve bakım geçmişini gör."
      action={
        <Link
          href="/vehicles/new"
          className="inline-flex h-[42px] items-center gap-2 rounded-md px-4 text-[13.5px] font-bold rounded-lg border border-primary-edge bg-primary text-on-primary hover:bg-primary-hover transition-colors"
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
        <div className="flex flex-col items-center rounded-md border border-dashed border-border-strong bg-surface/30 py-20 text-center">
          <span className="flex h-12 w-12 items-center justify-center rounded-md text-brand ring-1 ring-brand/15">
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
            className="mt-6 inline-flex items-center gap-2 rounded-md px-5 py-2.5 text-sm font-bold rounded-lg border border-primary-edge bg-primary text-on-primary hover:bg-primary-hover transition-colors"
          >
            <Plus size={16} />
            Araç ekle
          </Link>
        </div>
      )}

      {vehicles && vehicles.length > 0 && (
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {vehicles.map((v) => {
            const state = reports[v.id] ?? { status: "pending" as const, report: null };
            return (
              <div key={v.id}>
                <VehicleCard
                  vehicle={v}
                  status={state.status}
                  report={state.report}
                  href={`/vehicles/${v.id}`}
                />
              </div>
            );
          })}
        </div>
      )}
    </AppShell>
  );
}
