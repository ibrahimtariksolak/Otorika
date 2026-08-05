"use client";

import Link from "next/link";
import type { ReactNode } from "react";
import { Sparkles } from "lucide-react";
import { AuthGuard } from "@/components/AuthGuard";
import { AppSidebar, MobileNavStrip } from "@/components/AppSidebar";

interface AppShellProps {
  children: ReactNode;
  /** Üst çubuktaki başlık. Verilmezse çubuk yalnızca eylemleri gösterir. */
  title?: string;
  subtitle?: string;
  /** Sağdaki birincil eylem. Verilmezse varsayılan "Yeni teşhis" gösterilir. */
  action?: ReactNode;
}

/**
 * Giriş yapılmış alanın uygulama kabuğu: sol kenar navigasyonu + üst çubuk.
 *
 * Tasarımdaki yerleşim (1440×900) sabit kenar çubuğu ve kaydırılan içerik
 * alanı üzerine kurulu. Dar ekranlarda kenar çubuğu gizlenip yerine yatay
 * bir bağlantı şeridi geçer -- tasarım masaüstü için yapılmış, ama uygulama
 * telefonda kullanılamaz hale gelmemeli.
 *
 * Yetki kontrolü burada (AuthGuard): kabuğu kullanan her sayfa otomatik
 * olarak korunur, sayfa sayfa tekrar etmeye gerek kalmaz.
 */
export function AppShell({ children, title, subtitle, action }: AppShellProps) {
  return (
    <AuthGuard>
      <div className="flex min-h-screen flex-1">
        <AppSidebar />

        <div className="flex min-w-0 flex-1 flex-col">
          <MobileNavStrip />

          <header className="flex min-h-[76px] flex-wrap items-center gap-4 border-b border-border px-6 py-4 lg:px-8">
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
                  className="inline-flex h-[42px] items-center gap-2 rounded-xl bg-gradient-to-r from-brand to-brand-deep px-4 text-[13.5px] font-bold text-on-brand transition-opacity hover:opacity-90"
                >
                  <Sparkles size={15} />
                  Satın alma raporu
                </Link>
              )}
            </div>
          </header>

          <main className="flex-1 px-6 py-7 lg:px-8">{children}</main>
        </div>
      </div>
    </AuthGuard>
  );
}
