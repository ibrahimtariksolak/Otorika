import Link from "next/link";
import { Wordmark } from "@/components/Logo";

const REPO_URL = "https://github.com/ibrahimtariksolak/Otorika";

/**
 * Alt bilgi: kaynaklar ve sorumluluk sınırı.
 *
 * Veri kaynakları burada açıkça adıyla anılıyor -- MOT verisi OGL v3.0
 * lisansıyla geliyor ve atıf ZORUNLU; NHTSA kamu malı ama kullanıcı
 * verinin nereden geldiğini bilmeli (ABD pazarı olduğu için Türkiye'deki
 * araçlarda kapsam düşük).
 */
export function Footer() {
  return (
    <footer className="print:hidden mt-auto border-t border-border bg-surface">
      <div className="mx-auto grid max-w-6xl gap-10 px-5 py-10 md:grid-cols-[1.2fr_1fr_1fr]">
        <div>
          <Wordmark className="h-[13px] w-auto text-ink" />
          <p className="mt-4 max-w-sm text-sm text-foreground-muted">
            İkinci el araç almadan önce o modelin bilinen kronik arızalarını ve
            resmî muayene istatistiklerini gösteren açık kaynak bir proje.
          </p>
          <a
            href={REPO_URL}
            className="mt-4 inline-block text-sm font-medium text-brand underline-offset-2 hover:underline"
          >
            Kaynak kodu GitHub&apos;da
          </a>
        </div>

        <div>
          <p className="eyebrow">Araçlar</p>
          <ul className="mt-3 space-y-2 text-sm">
            <li><Link className="hover:underline" href="/vehicle-report">Satın alma raporu</Link></li>
            <li><Link className="hover:underline" href="/chronic-issues">Kronik arızalar</Link></li>
            <li><Link className="hover:underline" href="/compare">Karşılaştır</Link></li>
            <li><Link className="hover:underline" href="/dtc">Arıza kodları</Link></li>
            <li><Link className="hover:underline" href="/news">Haberler</Link></li>
          </ul>
        </div>

        <div>
          <p className="eyebrow">Veri kaynakları</p>
          <ul className="mt-3 space-y-2 text-sm text-foreground-muted">
            <li>NHTSA şikâyet veritabanı (ABD, kamu malı)</li>
            <li>DVSA MOT muayene sonuçları (Birleşik Krallık, OGL v3.0)</li>
            <li>Editoryal kayıtlar (en az iki bağımsız kaynakla)</li>
          </ul>
        </div>
      </div>

      {/*
        Sorumluluk sınırı: uygulama bir ön bilgilendirme aracı, teşhis
        otoritesi değil. Bunu görünür bir yerde söylemek hem dürüstlük
        hem de yanlış teşhis sorumluluğuna karşı temel bir önlem.
      */}
      <div className="border-t border-border">
        <p className="mx-auto max-w-6xl px-5 py-5 text-xs leading-relaxed text-foreground-dim">
          Otorika&apos;daki bilgiler ön bilgilendirme amaçlıdır ve ekspertiz ya da
          yetkili serviste yapılacak fiziksel kontrolün yerini tutmaz. Kayıtlar
          belirli bir aracın değil, o modelin genel durumunu gösterir. Puan
          verilmez: şikâyet sayısı, yolda kaç araç olduğu bilinmeden
          güvenilirlik ölçüsü değildir.
        </p>
      </div>
    </footer>
  );
}
