import Link from "next/link";
import { AlertCircle, Car, Info } from "lucide-react";
import { Chip } from "@/components/ui/Chip";
import { HoverLift } from "@/components/motion/HoverLift";
import type { Vehicle, VehicleReport } from "@/types";

export type VehicleCardStatus = "pending" | "ready" | "unavailable";

interface VehicleCardProps {
  vehicle: Vehicle;
  /**
   * "pending": rapor henüz istenmedi/geliyor -- rozet gösterilmez.
   * "unavailable": istek başarısız oldu -- rozet gösterilmez ama bu da
   *   sessizce atlanmaz, kullanıcıya söylenir.
   * "ready": rapor geldi -- rozetler ya da "kayıt yok" notu gösterilir.
   *
   * İKİ DEĞİL ÜÇ DURUM kasıtlı: "henüz sormadık" ile "sorduk, başarısız
   * olduk" ikisini de `report: null`'da birleştirmek, ikisini de "sorduk,
   * 0 arıza çıktı" ile ayırt edilemez kılardı -- NoDataNotice'ın önlemeye
   * çalıştığı karışıklığın aynısı, bir katman yukarıda.
   */
  status: VehicleCardStatus;
  report: VehicleReport | null;
  href: string;
}

export function VehicleCard({ vehicle, status, report, href }: VehicleCardProps) {
  return (
    <Link href={href} className="block">
      <HoverLift className="card p-5">
        <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br from-brand/25 to-brand/5 text-brand ring-1 ring-brand/15">
          <Car size={19} />
        </span>
        <h3 className="mt-4 font-display text-base font-semibold">
          {vehicle.brand} {vehicle.model}
        </h3>
        <p className="mt-1 text-[12.5px] text-foreground-dim tabular-nums">
          {vehicle.year} · {vehicle.mileage_km.toLocaleString("tr-TR")} km
          {vehicle.engine_code ? ` · ${vehicle.engine_code}` : ""}
        </p>

        {status === "pending" && (
          <div className="mt-3 h-5 w-24 animate-pulse rounded-full bg-surface-muted" />
        )}

        {status === "unavailable" && (
          <p className="mt-3 flex items-center gap-1.5 text-xs text-foreground-dim">
            <AlertCircle size={12} />
            Arıza/muayene verisi şu an yüklenemedi
          </p>
        )}

        {status === "ready" && <VehicleCardBadges report={report} />}
      </HoverLift>
    </Link>
  );
}

/**
 * Rozet satırı -- kartın gövdesinden ayrı bir bileşen, çünkü
 * `/vehicles/[id]` başlığı kendi düzenini kullanıyor ve yalnızca bu
 * rozetleri (tüm `VehicleCard`'ı değil) gömmesi gerekiyor.
 */
export function VehicleCardBadges({ report }: { report: VehicleReport | null }) {
  if (!report) return null;

  const topStat = report.inspection_stats[0];
  const hasNothing = report.issue_count === 0 && report.inspection_stats.length === 0;

  if (hasNothing) {
    return (
      <p className="mt-3 flex items-start gap-1.5 text-xs leading-relaxed text-foreground-muted">
        <Info size={12} className="mt-0.5 shrink-0 text-accent" />
        Bu araç için henüz kayıt yok — sorunsuz olduğu anlamına gelmez.
      </p>
    );
  }

  return (
    <div className="mt-3 flex flex-wrap gap-1.5">
      {report.issue_count > 0 && (
        <Chip label={`${report.issue_count} bilinen arıza`} tone="brand" />
      )}
      {report.safety_critical_count > 0 && (
        <Chip label={`${report.safety_critical_count} güvenlik kritik`} tone="danger" />
      )}
      {topStat && (
        <span title="Bu veri yalnızca muayenede bakılan sistemleri kapsar (motor/şanzıman hariç).">
          <Chip
            label={`${topStat.component_label} ${topStat.relative_risk.toLocaleString("tr-TR", { maximumFractionDigits: 1 })}× ortalama`}
            tone="accent"
          />
        </span>
      )}
    </div>
  );
}
