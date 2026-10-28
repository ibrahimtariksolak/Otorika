import type { ReactNode } from "react";
import type { Metadata } from "next";
import { AdminGuard } from "@/components/AdminGuard";
import { AdminNav } from "@/components/AdminNav";

export const metadata: Metadata = {
  title: "Yönetici paneli — Otorika",
  // Yönetici sayfaları arama motorlarında görünmemeli.
  robots: { index: false, follow: false },
};

/**
 * Yönetici alanının düzeni.
 *
 * /admin altındaki TÜM sayfalar bu layout'tan geçer; yani yetki kontrolü
 * (AdminGuard) sayfa sayfa tekrarlanmaz ve yeni bir admin sayfası eklendiğinde
 * korumayı eklemeyi unutmak mümkün olmaz. Yine de asıl güvenlik sınırı
 * backend'deki `require_admin`'dir -- burası yalnızca arayüz katmanı.
 */
export default function AdminLayout({ children }: { children: ReactNode }) {
  return (
    <AdminGuard>
      <AdminNav />
      {children}
    </AdminGuard>
  );
}
