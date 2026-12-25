"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { VehiclePicker, type VehicleSelection } from "@/components/VehiclePicker";
import { Button } from "@/components/ui/Button";

/**
 * Ana sayfanın kendisi bir araç sorgusu: ürünün değerini ilk ekranda
 * göstermenin en kısa yolu, kullanıcının aracını hemen sormasına izin
 * vermek. Rapor sayfası aynı parametreleri okuyup aracı tekrar seçtirmeden
 * açılıyor (bkz. vehicle-report/page.tsx formFromParams).
 */
export function HomeLookup() {
  const router = useRouter();
  const [value, setValue] = useState<VehicleSelection>({
    brand: "",
    model: "",
    engine_code: "",
    year: "",
  });

  const ready = value.brand.trim() !== "" && value.model.trim() !== "";

  return (
    <form
      onSubmit={(event) => {
        event.preventDefault();
        if (!ready) return;
        const params = new URLSearchParams();
        for (const [key, raw] of Object.entries(value)) {
          const v = raw.trim();
          if (v) params.set(key, v);
        }
        router.push(`/vehicle-report?${params.toString()}`);
      }}
      className="flex flex-col gap-4"
    >
      <VehiclePicker value={value} onChange={setValue} />
      <Button type="submit" disabled={!ready} className="w-full sm:w-auto sm:self-start">
        Raporu göster
      </Button>
    </form>
  );
}
