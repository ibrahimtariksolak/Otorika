"use client";

import { useState, type FormEvent } from "react";
import { Input } from "@/components/ui/Input";
import { Button } from "@/components/ui/Button";
import { VehiclePicker } from "@/components/VehiclePicker";
import { modelYearError } from "@/lib/model-year";

export interface VehicleFormValues {
  brand: string;
  model: string;
  engine_code: string;
  year: number | string;
  mileage_km: number | string;
  plate: string;
  vin: string;
}

interface VehicleFormProps {
  initial?: Partial<VehicleFormValues>;
  submitLabel: string;
  loading?: boolean;
  error?: string | null;
  onSubmit: (values: VehicleFormValues) => void;
}

const EMPTY: VehicleFormValues = {
  brand: "",
  model: "",
  engine_code: "",
  year: new Date().getFullYear(),
  mileage_km: 0,
  plate: "",
  vin: "",
};

/**
 * Araç ekleme ve düzenleme ekranlarının ORTAK formu.
 *
 * Tek bir yerde durması önemli: iki ayrı kopya olsaydı yıl doğrulaması
 * birinde eklenip diğerinde unutulabilirdi -- nitekim eskiden ekleme
 * formunda hiç sınır yoktu ve kullanıcı 2098 girebiliyordu.
 */
export function VehicleForm({
  initial,
  submitLabel,
  loading,
  error,
  onSubmit,
}: VehicleFormProps) {
  const [form, setForm] = useState<VehicleFormValues>({ ...EMPTY, ...initial });
  const [touched, setTouched] = useState(false);

  const yearError = modelYearError(form.year);
  const missingRequired = !form.brand.trim() || !form.model.trim();

  function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setTouched(true);
    // Sunucu zaten doğruluyor; burada durdurmak kullanıcıyı gidip
    // gelmekten kurtarır.
    if (yearError || missingRequired) return;
    onSubmit(form);
  }

  return (
    <form onSubmit={handleSubmit} className="flex flex-col gap-4">
      <VehiclePicker
        value={{
          brand: form.brand,
          model: form.model,
          engine_code: form.engine_code,
          year: String(form.year ?? ""),
        }}
        onChange={(v) => setForm({ ...form, ...v })}
        yearRequired
      />

      <div className="grid grid-cols-2 gap-4">
        <Input
          label="Kilometre"
          type="number"
          required
          min={0}
          max={3_000_000}
          placeholder="Kilometre giriniz (ör. 120000)"
          value={form.mileage_km}
          onChange={(e) => setForm({ ...form, mileage_km: e.target.value })}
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

      <Button type="submit" loading={loading} className="mt-2 w-full">
        {submitLabel}
      </Button>
    </form>
  );
}
