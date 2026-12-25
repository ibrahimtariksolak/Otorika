"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { ArrowRight, ClipboardList, Pencil, Wrench } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { useAuth } from "@/lib/auth-context";
import { api } from "@/lib/api";
import type { Vehicle, VehicleReport } from "@/types";
import { VehicleCardBadges } from "@/components/VehicleCard";

/*
  Sağlık puanı (health_passport.score) burada BİLEREK gösterilmiyor.
  Ölçüldü (2026-12-25): puan bakım kayıtlarından değil, yalnızca LLM
  teşhislerinin aciliyetinden düşülerek hesaplanıyor
  (app/services/health_score_service.py). LLM kapalıyken hiçbir teşhis
  oluşmaz ve her araç sonsuza dek "100 / İyi durumda" görünürdü -- "veri
  yok"u "sorun yok" diye sunmak. Puan, paydası olan bir veriye (bakım
  kayıtları) dayanana kadar arayüze dönmemeli.
*/

function VehicleDetailContent() {
  const params = useParams<{ id: string }>();
  const { token } = useAuth();
  const [vehicle, setVehicle] = useState<Vehicle | null>(null);
  const [report, setReport] = useState<VehicleReport | null>(null);

  useEffect(() => {
    if (!token || !params.id) return;
    api.getVehicle(params.id, token).then(setVehicle);
  }, [token, params.id]);

  useEffect(() => {
    if (!vehicle) return;
    // Token BİLEREK gönderilmiyor -- bkz. dashboard/page.tsx'teki aynı
    // gerekçe: bu, kullanıcının SAHİP OLDUĞU aracın dahili bir özeti,
    // "sorgulama geçmişi"ne yazılmamalı.
    api
      .vehicleReport({
        brand: vehicle.brand,
        model: vehicle.model,
        engine_code: vehicle.engine_code ?? undefined,
        year: vehicle.year,
        mileage_km: vehicle.mileage_km,
      })
      .then(setReport)
      .catch(() => null);
  }, [vehicle]);

  if (!vehicle) {
    return (
      <AppShell>
        <div className="flex items-center justify-center py-24">
          <div className="h-6 w-6 animate-spin rounded-full border-2 border-border border-t-primary" />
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
        <div className="mb-5 flex justify-end">
          <Link
            href={`/vehicles/${vehicle.id}/edit`}
            className="inline-flex items-center gap-1.5 text-sm text-foreground-muted transition-colors hover:text-foreground"
          >
            <Pencil size={14} />
            Aracı düzenle
          </Link>
        </div>

        {/* Ürünün bu modelde bildiği kronik arıza/muayene özeti -- bu araca
            özgü DEĞİL, marka/model/motora ait. `report` yüklendiyse kart HER
            ZAMAN gösterilir: kayıt sayısı sıfır olsa bile VehicleCardBadges
            bunu "kayıt yok" diye açıkça söyler -- sessizce gizlemek "veri
            yok" ile "sorun yok"u ayırt edilemez kılardı. */}
        {report && (
          <section className="card p-5">
            <p className="eyebrow">Bu modelde bilinen kayıtlar</p>
            <VehicleCardBadges report={report} />
          </section>
        )}

        <div className="mt-4 grid gap-3 sm:grid-cols-2">
          <RowLink
            href={`/vehicle-report?brand=${encodeURIComponent(vehicle.brand)}&model=${encodeURIComponent(vehicle.model)}&year=${vehicle.year}`}
            icon={<ClipboardList size={17} />}
            title="Modelin tam raporu"
            text="Sistem bazlı kayıtlar, muayene oranları, kontrol listesi"
          />
          {/* Bakım günlüğü: kullanıcıyı uygulamaya geri getiren asıl giriş
              noktası bu; kayıtlar yalnızca bu araca aittir. */}
          <RowLink
            href={`/vehicles/${vehicle.id}/maintenance`}
            icon={<Wrench size={17} />}
            title="Bakım geçmişi"
            text="Yapılan bakımları ve masrafları kaydet"
          />
        </div>
      </div>
    </AppShell>
  );
}

function RowLink({
  href,
  icon,
  title,
  text,
}: {
  href: string;
  icon: React.ReactNode;
  title: string;
  text: string;
}) {
  return (
    <Link href={href} className="card group flex items-center justify-between gap-4 px-5 py-4">
      <span className="flex items-start gap-3">
        <span className="mt-0.5 text-foreground-muted">{icon}</span>
        <span>
          <span className="block font-medium">{title}</span>
          <span className="block text-sm text-foreground-muted">{text}</span>
        </span>
      </span>
      <ArrowRight size={16} className="shrink-0 text-foreground-dim group-hover:text-foreground" />
    </Link>
  );
}

export default function VehicleDetailPage() {
  return (
    <VehicleDetailContent />
  );
}
