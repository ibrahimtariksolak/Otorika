"use client";

import { useState, type FormEvent } from "react";
import { Input } from "@/components/ui/Input";
import { Button } from "@/components/ui/Button";
import { Autocomplete } from "@/components/ui/Autocomplete";
import {
  ALL_ENGINE_CODES,
  ALL_MODELS,
  CAR_BRANDS,
  CAR_MODELS,
  ENGINE_CODES,
} from "@/lib/car-data";
import { MIN_MODEL_YEAR, maxModelYear, modelYearError } from "@/lib/model-year";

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
        <div>
          <Input
            label="Model yılı"
            type="number"
            required
            // min/max tarayıcının kendi doğrulamasını da devreye sokar;
            // klavyeden elle yazan kullanıcı için aşağıdaki mesaj var.
            min={MIN_MODEL_YEAR}
            max={maxModelYear()}
            value={form.year}
            onChange={(e) => setForm({ ...form, year: e.target.value })}
            onBlur={() => setTouched(true)}
          />
          {touched && yearError && (
            <p className="mt-1 text-xs text-danger">{yearError}</p>
          )}
        </div>
        <Input
          label="Kilometre"
          type="number"
          required
          min={0}
          max={3_000_000}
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
