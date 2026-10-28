"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { ExternalLink, LayoutDashboard, LogOut, Inbox, Newspaper, ShieldCheck } from "lucide-react";
import { useAuth } from "@/lib/auth-context";

const LINKS = [
  { href: "/admin", label: "Genel bakış", icon: LayoutDashboard },
  { href: "/admin/moderation", label: "Moderasyon", icon: Inbox },
  { href: "/admin/news", label: "Haberler", icon: Newspaper },
];

/**
 * Yönetici alanının kendi üst menüsü.
 *
 * Kullanıcı menüsünden (Navbar / AppShell) bilinçli olarak ayrı:
 * yöneticinin kullanıcı gibi gezinmesi değil, yönetim işini yapması
 * bekleniyor. Farklı renk şeridi ve "YÖNETİCİ" etiketi, hangi alanda
 * olduğunu her an belli eder -- yanlışlıkla üretim verisi üzerinde
 * işlem yapmayı zorlaştıran basit ama etkili bir işaret.
 */
export function AdminNav() {
  const { user, logout } = useAuth();
  const pathname = usePathname();

  return (
    <header className="sticky top-0 z-40 border-b border-brand/25 bg-surface/90 backdrop-blur">
      {/* Üstteki ince marka şeridi: kullanıcı arayüzünde yok, buranın
          farklı bir alan olduğunu ilk bakışta söyler. */}
      <div className="h-1 w-full bg-brand" />

      <div className="mx-auto flex h-16 max-w-5xl items-center justify-between gap-4 px-6">
        <div className="flex items-center gap-6">
          <Link href="/admin" className="flex items-center gap-2 shrink-0">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-brand-strong to-brand-deep text-on-brand shadow-glow">
              <ShieldCheck size={17} />
            </span>
            <span className="font-display font-semibold">
              Otorika
              <span className="ml-1.5 rounded bg-brand/12 px-1.5 py-0.5 text-[10px] font-bold tracking-wide text-brand align-middle">
                YÖNETİCİ
              </span>
            </span>
          </Link>

          <nav className="hidden items-center gap-1 sm:flex">
            {LINKS.map((link) => {
              const active =
                pathname === link.href ||
                (link.href !== "/admin" && pathname.startsWith(link.href));
              return (
                <Link
                  key={link.href}
                  href={link.href}
                  className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-sm transition-colors ${
                    active
                      ? "bg-brand/10 font-medium text-brand"
                      : "text-foreground-muted hover:text-foreground"
                  }`}
                >
                  <link.icon size={15} />
                  {link.label}
                </Link>
              );
            })}
          </nav>
        </div>

        <div className="flex items-center gap-4">
          <Link
            href="/dashboard"
            className="inline-flex items-center gap-1.5 text-sm text-foreground-muted transition-colors hover:text-foreground"
          >
            <ExternalLink size={14} />
            <span className="hidden md:inline">Siteye dön</span>
          </Link>
          {user && (
            <span className="hidden text-sm text-foreground-muted lg:inline">
              {user.email}
            </span>
          )}
          <button
            onClick={() => {
              // Sert yönlendirme: bkz. AppSidebar.tsx'teki aynı gerekçe
              // (istemci taraflı push, AdminGuard'ın /login yönlendirmesiyle
              // yarışabiliyor).
              logout();
              window.location.href = "/";
            }}
            className="inline-flex items-center gap-1.5 text-sm text-foreground-muted transition-colors hover:text-foreground"
          >
            <LogOut size={15} />
            <span className="hidden sm:inline">Çıkış</span>
          </button>
        </div>
      </div>

      {/* Küçük ekranda sekmeler alta iner */}
      <nav className="flex gap-1 border-t border-border px-6 py-2 sm:hidden">
        {LINKS.map((link) => {
          const active =
            pathname === link.href ||
            (link.href !== "/admin" && pathname.startsWith(link.href));
          return (
            <Link
              key={link.href}
              href={link.href}
              className={`inline-flex flex-1 items-center justify-center gap-1.5 rounded-lg px-3 py-1.5 text-sm transition-colors ${
                active ? "bg-brand/10 font-medium text-brand" : "text-foreground-muted"
              }`}
            >
              <link.icon size={15} />
              {link.label}
            </Link>
          );
        })}
      </nav>
    </header>
  );
}
