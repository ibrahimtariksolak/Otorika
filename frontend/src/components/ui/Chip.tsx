/**
 * Küçük yuvarlak rozet -- kayıt sayısı, kategori ya da uyarı için.
 *
 * Önceden `vehicle-report/page.tsx` içinde sayfa-yerel bir fonksiyondu.
 * `VehicleCard` aynı ton mantığını (neutral/brand/danger/accent) tekrar
 * ihtiyaç duyunca buraya çıkarıldı -- tek kaynaktan sürüklenmeyi önler.
 */
export function Chip({
  label,
  tone = "neutral",
}: {
  label: string;
  tone?: "neutral" | "brand" | "danger" | "accent";
}) {
  const styles = {
    neutral: "bg-surface-muted text-foreground-muted",
    brand: "bg-brand/10 text-brand",
    danger: "bg-danger/10 text-danger",
    accent: "bg-accent/10 text-accent",
  }[tone];
  return (
    <span className={`rounded-full px-3 py-1 text-xs font-semibold ${styles}`}>
      {label}
    </span>
  );
}
