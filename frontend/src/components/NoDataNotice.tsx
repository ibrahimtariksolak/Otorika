import { Info } from "lucide-react";

/**
 * "Kayıt bulunamadı" durumunun DÜRÜST açıklaması.
 *
 * Tek bir bileşende toplanmasının sebebi: bu mesaj ürünün en kritik
 * cümlesi ve her ekranda AYNI olmak zorunda. Ayrı ayrı yazılsaydı biri
 * güncellenip diğeri unutulur, bir ekranda "kayıt yok" deyip bırakan
 * başka bir ekran kalırdı.
 *
 * Neden bu kadar önemli: veritabanımızda kayıt olmaması, aracın sorunsuz
 * olduğu anlamına GELMEZ -- yalnızca elimizde yeterli veri olmadığını
 * gösterir. Kullanıcı boş sonucu "temiz araç" diye okursa, ürün ona
 * yanlış bir güven vermiş olur. Bu, sahip olmadığımız bir bilgiyi varmış
 * gibi sunmanın en sinsi hâli.
 */
export function NoDataNotice({
  /** Ekrana özel ilk cümle. */
  headline = "Bu araç için veritabanımızda kayıtlı kronik arıza bulunamadı.",
}: {
  headline?: string;
}) {
  return (
    <div className="flex gap-3 rounded-xl border border-accent/20 bg-accent/5 p-4 shadow-sm">
      <Info size={16} className="mt-0.5 shrink-0 text-accent" />
      <div className="text-sm leading-relaxed text-foreground-muted">
        <p>{headline}</p>
        <p className="mt-2">
          <strong className="text-foreground">
            Bu, aracın sorunsuz olduğu anlamına gelmez.
          </strong>{" "}
          Yalnızca elimizde yeterli veri olmadığını gösterir. Veritabanımız
          hâlâ büyüyor ve özellikle Türkiye pazarına özgü modellerde eksik.
          Karar vermeden önce yetkili serviste ekspertiz yaptırın.
        </p>
      </div>
    </div>
  );
}
