"use client";

import { useEffect, useState } from "react";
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
    <span className="inline-flex items-center gap-2 text-sm text-foreground-muted tabular">
      <span aria-hidden className="h-2 w-2 bg-mark" />
      <span>
        <strong className="font-semibold text-foreground">
          {stats.issue_count.toLocaleString("tr-TR")}
        </strong>{" "}
        kronik arıza kaydı ·{" "}
        <strong className="font-semibold text-foreground">{stats.brand_count}</strong> marka
      </span>
    </span>
  );
}
