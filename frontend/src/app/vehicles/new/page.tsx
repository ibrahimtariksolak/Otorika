"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { VehicleForm, type VehicleFormValues } from "@/components/VehicleForm";
import { FadeIn } from "@/components/motion/FadeIn";
import { api, ApiError } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";

/**
 * URL'den ön-doldurma: hızlı teşhis sonucundaki "garajına ekle" daveti
 * aracı tekrar seçtirmemek için marka/model/motor/yıl/km'yi buraya taşır.
 * Kullanıcının az önce girdiği bilgiyi ikinci kez istemek, davetin
 * kendisini anlamsız kılardı.
 */
function initialFromQuery(params: URLSearchParams): Partial<VehicleFormValues> {
  const initial: Partial<VehicleFormValues> = {};
  for (const key of ["brand", "model", "engine_code"] as const) {
    const value = params.get(key);
    if (value) initial[key] = value;
  }
  for (const key of ["year", "mileage_km"] as const) {
    const value = Number(params.get(key));
    if (Number.isFinite(value) && value > 0) initial[key] = value;
  }
  return initial;
}

function NewVehicleContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { token } = useAuth();
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(values: VehicleFormValues) {
    if (!token) return;
    setError(null);
    setLoading(true);
    try {
      const vehicle = await api.createVehicle(
        {
          brand: values.brand,
          model: values.model,
          engine_code: values.engine_code || undefined,
          year: Number(values.year),
          mileage_km: Number(values.mileage_km),
          plate: values.plate || undefined,
          vin: values.vin || undefined,
        },
        token
      );
      router.push(`/vehicles/${vehicle.id}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Araç oluşturulamadı.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <AppShell
      title="Araç ekle"
      subtitle="Marka/model/motor bilgisi kronik arıza eşleşmesi için kullanılır."
    >
      <div className="max-w-lg">
        <FadeIn>
          <VehicleForm
            initial={initialFromQuery(new URLSearchParams(searchParams.toString()))}
            submitLabel="Aracı ekle"
            loading={loading}
            error={error}
            onSubmit={handleSubmit}
          />
        </FadeIn>
      </div>
    </AppShell>
  );
}

export default function NewVehiclePage() {
  return (
    <Suspense>
      <NewVehicleContent />
    </Suspense>
  );
}
