"use client";

import Link from "next/link";
import type { ReactNode } from "react";
import { LogOut } from "lucide-react";
import { AuthGuard } from "@/components/AuthGuard";
import { AppSidebar, MobileNavStrip } from "@/components/AppSidebar";
import { useAuth } from "@/lib/auth-context";

interface AppShellProps {
  children: ReactNode;
  /** Üst çubuktaki başlık. Verilmezse çubuk yalnızca eylemleri gösterir. */
  title?: string;
  subtitle?: string;
  /** Sağdaki birincil eylem. Verilmezse "Satın alma raporu" gösterilir. */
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

        <header className="print:hidden flex min-h-[64px] flex-wrap items-center gap-4 border-b border-border bg-surface px-6 py-3 lg:px-8">
          {title && (
            <div className="min-w-0">
              <h1 className="font-display text-lg font-semibold">{title}</h1>
              {subtitle && (
                <p className="text-sm text-foreground-muted tabular">{subtitle}</p>
              )}
            </div>
          )}

          <div className="ml-auto flex items-center gap-2">
            {action ?? (
              <Link
                href="/vehicle-report"
                className="inline-flex h-9 items-center rounded-lg border border-primary-edge bg-primary px-3.5 text-sm font-semibold text-on-primary transition-colors hover:bg-primary-hover"
              >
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
              className="flex h-9 w-9 shrink-0 items-center justify-center rounded text-foreground-dim transition-colors hover:bg-surface-sunken hover:text-foreground"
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
