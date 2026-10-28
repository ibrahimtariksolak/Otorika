"use client";

import Link from "next/link";
import type { ReactNode } from "react";
import { LogOut, Sparkles } from "lucide-react";
import { AuthGuard } from "@/components/AuthGuard";
import { AppSidebar, MobileNavStrip } from "@/components/AppSidebar";
import { useAuth } from "@/lib/auth-context";

interface AppShellProps {
  children: ReactNode;
  /** Üst çubuktaki başlık. Verilmezse çubuk yalnızca eylemleri gösterir. */
  title?: string;
  subtitle?: string;
  /** Sağdaki birincil eylem. Verilmezse varsayılan "Yeni teşhis" gösterilir. */
  action?: ReactNode;
}

/**
 * Giriş yapılmış alanın kabuk YERLEŞİMİ: sol kenar navigasyonu + üst çubuk.
 * Yetki kontrolü YAPMAZ -- bkz. `AppShell` ve `PublicPageShell`.
 *
 * Tasarımdaki yerleşim (1440×900) sabit kenar çubuğu ve kaydırılan içerik
 * alanı üzerine kurulu. Dar ekranlarda kenar çubuğu gizlenip yerine yatay
 * bir bağlantı şeridi geçer -- tasarım masaüstü için yapılmış, ama uygulama
 * telefonda kullanılamaz hale gelmemeli.
 */
export function AppShellChrome({ children, title, subtitle, action }: AppShellProps) {
  const { logout } = useAuth();

  return (
    <div className="flex min-h-screen flex-1">
      <AppSidebar />

      <div className="flex min-w-0 flex-1 flex-col">
        <MobileNavStrip />

        <header className="print:hidden sticky top-0 z-30 flex min-h-[76px] flex-wrap items-center gap-4 border-b border-border bg-background/85 px-6 py-4 shadow-sm backdrop-blur-md lg:px-8">
          {title && (
            <div className="min-w-0">
              <h1 className="font-display text-xl font-semibold">{title}</h1>
              {subtitle && (
                <p className="mt-0.5 text-sm text-foreground-muted">{subtitle}</p>
              )}
            </div>
          )}

          <div className="ml-auto flex items-center gap-3">
            {action ?? (
              <Link
                href="/vehicle-report"
                className="inline-flex h-[42px] items-center gap-2 rounded-xl bg-gradient-to-r from-brand to-brand-deep px-4 text-[13.5px] font-bold text-on-brand shadow-glow transition-all hover:shadow-glow-lg hover:opacity-95"
              >
                <Sparkles size={15} />
                Satın alma raporu
              </Link>
            )}

            {/* Kenar çubuğundaki çıkış düğmesi Garaj listesi uzadıkça
                aşağı kayıyor. Üst çubuğun sağında her zaman erişilebilir
                ikinci bir çıkış noktası -- kaydırmaya bağlı değil. */}
            <button
              type="button"
              onClick={() => {
                // Sert yönlendirme: bkz. AppSidebar.tsx'teki aynı gerekçe
                // (istemci taraflı push, AuthGuard'ın /login yönlendirmesiyle
                // yarışabiliyor).
                logout();
                window.location.href = "/";
              }}
              aria-label="Çıkış yap"
              title="Çıkış yap"
              className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg text-foreground-dim transition-colors hover:bg-danger/10 hover:text-danger"
            >
              <LogOut size={16} />
            </button>
          </div>
        </header>

        <main className="flex-1 px-6 py-7 lg:px-8">{children}</main>
      </div>
    </div>
  );
}

/**
 * Giriş yapılmış alanın uygulama kabuğu: `AppShellChrome` + yetki kontrolü.
 *
 * Yetki kontrolü burada (AuthGuard): kabuğu kullanan her sayfa otomatik
 * olarak korunur, sayfa sayfa tekrar etmeye gerek kalmaz. Oturum
 * gerektirmeyen ama oturumla da kullanılabilen sayfalar (satın alma
 * raporu, kronik arıza veritabanı, arıza kodu) bunun yerine
 * `PublicPageShell` kullanır -- onlar misafiri /login'e atmamalı.
 */
export function AppShell(props: AppShellProps) {
  return (
    <AuthGuard>
      <AppShellChrome {...props} />
    </AuthGuard>
  );
}
