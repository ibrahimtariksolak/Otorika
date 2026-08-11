"use client";

import { useEffect, useState } from "react";
import { Sparkles } from "lucide-react";
import { api } from "@/lib/api";

/**
 * Ana sayfadaki "N kronik arıza kaydı · M marka" rozeti.
 *
 * Sayılar CANLI çekilir. Eskiden sabit yazılıydı ("285 kronik arıza kaydı
 * · 30 marka") ve veri yüklendikçe sessizce yanlışlaştı: NHTSA hattından
 * sonra gerçek sayı 9.000'i aştığı hâlde ekranda hâlâ 285 yazıyordu.
 *
 * Ürünün ana sayfasında yanlış bir sayı, "her iddianın arkasında
 * izlenebilir bir kayıt var" iddiasına gölge düşürür -- görülen ilk sayı
 * bile doğru değilse gerisine niye güvenilsin.
 *
 * İstek başarısız olursa rozet HİÇ gösterilmez. Yer tutucu bir sayı
 * göstermek, tam da kaçındığımız hatayı tekrarlamak olurdu.
 */
export function DatabaseStatsBadge() {
  const [stats, setStats] = useState<{
    issue_count: number;
    brand_count: number;
  } | null>(null);

  useEffect(() => {
    api
      .chronicIssueStats()
      .then(setStats)
      .catch(() => null);
  }, []);

  if (!stats || stats.issue_count === 0) return null;

  return (
    <span className="inline-flex items-center gap-1.5 rounded-full border border-brand/20 bg-brand/10 px-3 py-1 text-xs font-medium text-brand shadow-[0_0_0_1px_rgba(0,227,160,0.06)]">
      <span className="relative flex h-1.5 w-1.5">
        <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-brand opacity-60" />
        <span className="relative inline-flex h-1.5 w-1.5 rounded-full bg-brand" />
      </span>
      <Sparkles size={13} />
      {stats.issue_count.toLocaleString("tr-TR")} kronik arıza kaydı ·{" "}
      {stats.brand_count} marka
    </span>
  );
}
