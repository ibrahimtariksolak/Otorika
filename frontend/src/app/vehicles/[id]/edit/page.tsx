"use client";

import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Trash2 } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { ConfirmDialog } from "@/components/ConfirmDialog";
import { VehicleForm, type VehicleFormValues } from "@/components/VehicleForm";
import { Button } from "@/components/ui/Button";
import { FadeIn } from "@/components/motion/FadeIn";
import { api, ApiError } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import type { Vehicle } from "@/types";

function EditVehicleContent() {
  const router = useRouter();
  const params = useParams<{ id: string }>();
  const vehicleId = params.id;
  const { token } = useAuth();

  const [vehicle, setVehicle] = useState<Vehicle | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [deleting, setDeleting] = useState(false);

  useEffect(() => {
    if (!token) return;
    api
      .getVehicle(vehicleId, token)
      .then(setVehicle)
      .catch(() => setError("Araç yüklenemedi."));
  }, [token, vehicleId]);

  async function handleSubmit(values: VehicleFormValues) {
    if (!token) return;
    setError(null);
    setSaving(true);
    try {
      // PATCH kısmi: boş bırakılan opsiyonel alanlar `null` gönderilir ki
      // kullanıcı plakayı gerçekten SİLEBİLSİN. Gönderilmemesi "değiştirme"
      // demek olurdu ve silme imkânsızlaşırdı.
      await api.updateVehicle(
        vehicleId,
        {
          brand: values.brand,
          model: values.model,
          engine_code: values.engine_code || null,
          year: Number(values.year),
          mileage_km: Number(values.mileage_km),
          plate: values.plate || null,
          vin: values.vin || null,
        },
        token
      );
      router.push(`/vehicles/${vehicleId}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Araç güncellenemedi.");
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete() {
    if (!token) return;
    setDeleting(true);
    try {
      await api.deleteVehicle(vehicleId, token);
      router.push("/vehicles");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Araç silinemedi.");
      setConfirmDelete(false);
    } finally {
      setDeleting(false);
    }
  }

  if (!vehicle) {
    return (
      <AppShell title="Aracı düzenle">
        <p className="text-sm text-foreground-muted">
          {error ?? "Yükleniyor..."}
        </p>
      </AppShell>
    );
  }

  return (
    <AppShell
      title="Aracı düzenle"
      subtitle={`${vehicle.brand} ${vehicle.model}`}
    >
      <div className="max-w-lg">
        <FadeIn>
          <VehicleForm
            initial={{
              brand: vehicle.brand,
              model: vehicle.model,
              engine_code: vehicle.engine_code ?? "",
              year: vehicle.year,
              mileage_km: vehicle.mileage_km,
              plate: vehicle.plate ?? "",
              vin: vehicle.vin ?? "",
            }}
            submitLabel="Değişiklikleri kaydet"
            loading={saving}
            error={error}
            onSubmit={handleSubmit}
          />

          {/* Silme, kaydetmeden görsel olarak ayrılıyor: yanlışlıkla
              tıklanması en pahalı düğme bu. */}
          <div className="mt-10 rounded-xl border border-danger/30 bg-danger/5 p-4">
            <h3 className="text-sm font-semibold text-danger">Tehlikeli alan</h3>
            <p className="mt-1 text-xs leading-relaxed text-foreground-muted">
              Aracı silmek, ona bağlı bakım kayıtlarını ve teşhis geçmişini de
              siler. Bu işlem geri alınamaz.
            </p>
            <Button
              variant="danger"
              className="mt-3"
              onClick={() => setConfirmDelete(true)}
            >
              <Trash2 size={15} />
              Aracı sil
            </Button>
          </div>
        </FadeIn>
      </div>

      <ConfirmDialog
        open={confirmDelete}
        title="Araç silinsin mi?"
        description={`${vehicle.brand} ${vehicle.model} ve ona bağlı tüm bakım kayıtları ile teşhis geçmişi kalıcı olarak silinecek. Bu işlem geri alınamaz.`}
        confirmLabel="Evet, sil"
        destructive
        busy={deleting}
        onConfirm={handleDelete}
        onCancel={() => setConfirmDelete(false)}
      />
    </AppShell>
  );
}

export default function EditVehiclePage() {
  return <EditVehicleContent />;
}
