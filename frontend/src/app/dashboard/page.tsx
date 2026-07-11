"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Car, Plus } from "lucide-react";
import { AuthGuard } from "@/components/AuthGuard";
import { DashboardNav } from "@/components/DashboardNav";
import { useAuth } from "@/lib/auth-context";
import { api } from "@/lib/api";
import type { Vehicle } from "@/types";
import { Stagger, StaggerItem, FadeIn } from "@/components/motion/FadeIn";
import { HoverLift } from "@/components/motion/HoverLift";

function DashboardContent() {
  const { token } = useAuth();
  const [vehicles, setVehicles] = useState<Vehicle[] | null>(null);

  useEffect(() => {
    if (!token) return;
    api.listVehicles(token).then(setVehicles);
  }, [token]);

  return (
    <>
      <DashboardNav />
      <main className="flex-1">
        <div className="mx-auto max-w-5xl px-6 py-12">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-2xl font-semibold tracking-tight">Araçlarım</h1>
              <p className="mt-1 text-sm text-foreground-muted">
                Araçlarını yönet, teşhis geçmişini gör.
              </p>
            </div>
            <Link
              href="/vehicles/new"
              className="inline-flex items-center gap-2 bg-brand text-white font-medium px-4 py-2.5 rounded-lg hover:bg-brand-strong transition-colors text-sm"
            >
              <Plus size={16} />
              Araç ekle
            </Link>
          </div>

          {vehicles === null && (
            <div className="mt-16 flex justify-center">
              <div className="h-6 w-6 rounded-full border-2 border-border border-t-brand animate-spin" />
            </div>
          )}

          {vehicles && vehicles.length === 0 && (
            <FadeIn className="mt-16 flex flex-col items-center text-center py-16 rounded-2xl border border-dashed border-border">
              <span className="flex h-12 w-12 items-center justify-center rounded-xl bg-brand/10 text-brand">
                <Car size={22} />
              </span>
              <h2 className="mt-4 font-medium">Henüz araç eklemedin</h2>
              <p className="mt-1.5 text-sm text-foreground-muted max-w-xs">
                İlk aracını ekleyerek arıza teşhisi ve sağlık takibine başla.
              </p>
              <Link
                href="/vehicles/new"
                className="mt-6 inline-flex items-center gap-2 bg-brand text-white font-medium px-5 py-2.5 rounded-lg hover:bg-brand-strong transition-colors text-sm"
              >
                <Plus size={16} />
                Araç ekle
              </Link>
            </FadeIn>
          )}

          {vehicles && vehicles.length > 0 && (
            <Stagger className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {vehicles.map((v) => (
                <StaggerItem key={v.id}>
                  <Link href={`/vehicles/${v.id}`}>
                    <HoverLift className="rounded-2xl border border-border bg-surface p-5">
                      <span className="flex h-10 w-10 items-center justify-center rounded-lg bg-brand/10 text-brand">
                        <Car size={18} />
                      </span>
                      <h3 className="mt-4 font-medium">
                        {v.brand} {v.model}
                      </h3>
                      <p className="mt-1 text-sm text-foreground-muted">
                        {v.year} · {v.mileage_km.toLocaleString("tr-TR")} km
                        {v.engine_code ? ` · ${v.engine_code}` : ""}
                      </p>
                    </HoverLift>
                  </Link>
                </StaggerItem>
              ))}
            </Stagger>
          )}
        </div>
      </main>
    </>
  );
}

export default function DashboardPage() {
  return (
    <AuthGuard>
      <DashboardContent />
    </AuthGuard>
  );
}
