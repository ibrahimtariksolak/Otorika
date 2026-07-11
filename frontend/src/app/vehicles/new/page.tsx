"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { AuthGuard } from "@/components/AuthGuard";
import { DashboardNav } from "@/components/DashboardNav";
import { useAuth } from "@/lib/auth-context";
import { api, ApiError } from "@/lib/api";
import { Input } from "@/components/ui/Input";
import { Autocomplete } from "@/components/ui/Autocomplete";
import { ALL_ENGINE_CODES, ALL_MODELS, CAR_BRANDS, CAR_MODELS, ENGINE_CODES } from "@/lib/car-data";
import { Button } from "@/components/ui/Button";
import { FadeIn } from "@/components/motion/FadeIn";

function NewVehicleContent() {
  const router = useRouter();
  const { token } = useAuth();
  const [form, setForm] = useState({
    brand: "",
    model: "",
    engine_code: "",
    year: new Date().getFullYear(),
    mileage_km: 0,
    plate: "",
    vin: "",
  });
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    if (!token) return;
    setError(null);
    setLoading(true);
    try {
      const vehicle = await api.createVehicle(
        {
          brand: form.brand,
          model: form.model,
          engine_code: form.engine_code || undefined,
          year: Number(form.year),
          mileage_km: Number(form.mileage_km),
          plate: form.plate || undefined,
          vin: form.vin || undefined,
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
    <>
      <DashboardNav />
      <main className="flex-1">
        <div className="mx-auto max-w-lg px-6 py-12">
          <FadeIn>
            <h1 className="text-2xl font-semibold tracking-tight">Araç ekle</h1>
            <p className="mt-1.5 text-sm text-foreground-muted">
              Marka/model/motor bilgisi kronik arıza eşleşmesi için kullanılır.
            </p>

            <form onSubmit={onSubmit} className="mt-8 flex flex-col gap-4">
              <div className="grid grid-cols-2 gap-4">
                <Autocomplete
                  label="Marka"
                  required
                  placeholder="Marka giriniz"
                  suggestions={CAR_BRANDS}
                  value={form.brand}
                  onChange={(v) => setForm({ ...form, brand: v })}
                />
                <Autocomplete
                  label="Model"
                  required
                  placeholder="Model giriniz"
                  suggestions={CAR_MODELS[form.brand] ?? ALL_MODELS}
                  value={form.model}
                  onChange={(v) => setForm({ ...form, model: v })}
                />
              </div>
              <Autocomplete
                label="Motor kodu (opsiyonel)"
                placeholder="Motor kodu giriniz"
                suggestions={ENGINE_CODES[form.brand] ?? ALL_ENGINE_CODES}
                value={form.engine_code}
                onChange={(v) => setForm({ ...form, engine_code: v })}
              />
              <div className="grid grid-cols-2 gap-4">
                <Input
                  label="Yıl"
                  type="number"
                  required
                  value={form.year}
                  onChange={(e) => setForm({ ...form, year: Number(e.target.value) })}
                />
                <Input
                  label="Kilometre"
                  type="number"
                  required
                  value={form.mileage_km}
                  onChange={(e) => setForm({ ...form, mileage_km: Number(e.target.value) })}
                />
              </div>
              <div className="grid grid-cols-2 gap-4">
                <Input
                  label="Plaka (opsiyonel)"
                  value={form.plate}
                  onChange={(e) => setForm({ ...form, plate: e.target.value })}
                />
                <Input
                  label="Şasi no (opsiyonel)"
                  value={form.vin}
                  onChange={(e) => setForm({ ...form, vin: e.target.value })}
                />
              </div>
              {error && <p className="text-sm text-danger">{error}</p>}
              <Button type="submit" loading={loading} className="w-full mt-2">
                Aracı ekle
              </Button>
            </form>
          </FadeIn>
        </div>
      </main>
    </>
  );
}

export default function NewVehiclePage() {
  return (
    <AuthGuard>
      <NewVehicleContent />
    </AuthGuard>
  );
}
