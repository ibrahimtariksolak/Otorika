"use client";

import { useEffect, type ReactNode } from "react";
import { useRouter } from "next/navigation";
import { ShieldAlert } from "lucide-react";
import { useAuth } from "@/lib/auth-context";

/**
 * Yönetici sayfalarını normal kullanıcılardan gizler.
 *
 * ÖNEMLİ: Bu bir güvenlik sınırı DEĞİLDİR, yalnızca bir kullanıcı deneyimi
 * katmanıdır. Gerçek yetki kontrolü backend'de `require_admin` ile yapılır;
 * bu bileşen kaldırılsa bile normal kullanıcı admin API'sinden 403 alır.
 * Burada yaptığımız tek şey, yetkisi olmayan kişiye çalışmayacak bir ekran
 * göstermemek.
 */
export function AdminGuard({ children }: { children: ReactNode }) {
  const { user, loading, isAuthenticated } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!loading && !isAuthenticated) router.replace("/login");
  }, [loading, isAuthenticated, router]);

  if (loading || !isAuthenticated) {
    return (
      <div className="flex flex-1 items-center justify-center py-24">
        <div className="h-6 w-6 animate-spin rounded-full border-2 border-border border-t-brand" />
      </div>
    );
  }

  if (user?.role !== "admin") {
    return (
      <div className="flex flex-1 flex-col items-center justify-center gap-3 py-24 text-center">
        <ShieldAlert size={28} className="text-foreground-muted" />
        <p className="font-medium">Bu sayfaya erişim yetkin yok</p>
        <p className="max-w-sm text-sm leading-relaxed text-foreground-muted">
          Yönetici paneli yalnızca yönetici hesaplarına açıktır.
        </p>
      </div>
    );
  }

  return <>{children}</>;
}
