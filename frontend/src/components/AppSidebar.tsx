"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { LogOut, Plus } from "lucide-react";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { Wordmark } from "@/components/Logo";
import type { Vehicle } from "@/types";

const PLATFORM_LINKS = [
  { href: "/dashboard", label: "Garajım" },
  { href: "/vehicle-report", label: "Satın alma raporu" },
  { href: "/chronic-issues", label: "Kronik arızalar" },
  { href: "/compare", label: "Karşılaştır" },
  { href: "/dtc", label: "Arıza kodları" },
  { href: "/report-issue", label: "Arıza bildir" },
];

function isActive(pathname: string, href: string) {
  return pathname === href || (href !== "/dashboard" && pathname.startsWith(href));
}

/**
 * Uygulama kabuğunun sol kenar navigasyonu.
 *
 * İki bölümden oluşur: sabit bağlantılar ve kullanıcının araçlarını
 * gösteren GARAJ. Garaj bölümü, aracı seçmek için ayrı bir sayfaya gitmeyi
 * gereksiz kılıyor.
 *
 * Simgesiz metin bağlantıları: her bağlantının yanındaki ikon bilgi
 * taşımıyordu, yalnızca kalabalık yapıyordu. Etkin sayfa logodaki kehribar
 * çizgiyle işaretlenir.
 */
export function AppSidebar() {
  const { user, token, logout } = useAuth();
  const pathname = usePathname();
  const [vehicles, setVehicles] = useState<Vehicle[]>([]);

  useEffect(() => {
    if (!token) return;
    api.listVehicles(token).then(setVehicles).catch(() => null);
  }, [token]);

  return (
    <aside className="hidden w-[232px] shrink-0 flex-col border-r border-border bg-surface print:hidden lg:flex">
      <Link href="/" className="flex h-[64px] items-center border-b border-border px-5 text-ink">
        <Wordmark className="h-[14px] w-auto" />
      </Link>

      <nav className="flex flex-col px-3 py-4">
        {PLATFORM_LINKS.map((link) => (
          <SidebarLink
            key={link.href}
            href={link.href}
            label={link.label}
            active={isActive(pathname, link.href)}
          />
        ))}
      </nav>

      <div className="flex min-h-0 flex-1 flex-col border-t border-border px-3 py-4">
        <p className="eyebrow px-2 pb-2">Garaj</p>
        <div className="flex min-h-0 flex-1 flex-col overflow-y-auto">
          {vehicles.map((vehicle) => {
            const active = pathname.startsWith(`/vehicles/${vehicle.id}`);
            return (
              <Link
                key={vehicle.id}
                href={`/vehicles/${vehicle.id}`}
                className={`relative rounded px-2 py-2 ${
                  active ? "bg-surface-sunken" : "hover:bg-surface-sunken"
                }`}
              >
                {active && <ActiveMark />}
                <span className="block truncate text-sm font-medium">
                  {vehicle.brand} {vehicle.model}
                </span>
                <span className="block truncate text-xs text-foreground-dim tabular">
                  {vehicle.year} · {vehicle.mileage_km.toLocaleString("tr-TR")} km
                </span>
              </Link>
            );
          })}

          <Link
            href="/vehicles/new"
            className="mt-1 flex items-center gap-2 rounded px-2 py-2 text-sm text-foreground-muted hover:bg-surface-sunken hover:text-foreground"
          >
            <Plus size={14} />
            Araç ekle
          </Link>
        </div>
      </div>

      {user?.role === "admin" && (
        <Link
          href="/admin"
          className="border-t border-border px-5 py-3 text-sm text-foreground-muted hover:text-foreground"
        >
          Yönetim paneli
        </Link>
      )}

      <div className="flex items-center gap-3 border-t border-border px-5 py-4">
        <span className="min-w-0 flex-1">
          <span className="block truncate text-sm font-medium">{user?.full_name}</span>
          <span className="block truncate text-xs text-foreground-dim">{user?.email}</span>
        </span>
        <button
          type="button"
          onClick={() => {
            // router.push DEĞİL: bu sayfayı saran AuthGuard'ın effect'i
            // token null olur olmaz "/login"e yönlendiriyor, ve bu istemci
            // taraflı geçiş "/" navigasyonuyla YARIŞIYOR -- token değişimi
            // her zaman daha hızlı olduğu için AuthGuard kazanıyordu, yani
            // çıkış yapan kullanıcı ana sayfa yerine giriş ekranında
            // buluyordu kendini. Sert yönlendirme (tam sayfa yeniden
            // yükleme) bu yarışı tamamen ortadan kaldırıyor: eski React
            // ağacı hiç ayakta kalmıyor.
            logout();
            window.location.href = "/";
          }}
          aria-label="Çıkış yap"
          className="rounded p-1.5 text-foreground-dim hover:bg-surface-sunken hover:text-foreground"
        >
          <LogOut size={15} />
        </button>
      </div>
    </aside>
  );
}

function ActiveMark() {
  return <span aria-hidden className="absolute -left-3 top-2 bottom-2 w-[3px] bg-mark" />;
}

function SidebarLink({
  href,
  label,
  active,
}: {
  href: string;
  label: string;
  active: boolean;
}) {
  return (
    <Link
      href={href}
      aria-current={active ? "page" : undefined}
      className={`relative rounded px-2 py-2 text-sm ${
        active
          ? "bg-surface-sunken font-medium text-foreground"
          : "text-foreground-muted hover:bg-surface-sunken hover:text-foreground"
      }`}
    >
      {active && <ActiveMark />}
      {label}
    </Link>
  );
}

/**
 * Küçük ekranlarda sidebar gizlenir; aynı bağlantılar bu yatay şeritte
 * kaydırılabilir olarak sunulur.
 */
export function MobileNavStrip() {
  const pathname = usePathname();
  return (
    <div className="flex gap-5 overflow-x-auto border-b border-border bg-surface px-5 py-2.5 text-sm lg:hidden print:hidden">
      {PLATFORM_LINKS.map((link) => (
        <Link
          key={link.href}
          href={link.href}
          className={
            isActive(pathname, link.href)
              ? "shrink-0 font-medium text-foreground"
              : "shrink-0 text-foreground-muted hover:text-foreground"
          }
        >
          {link.label}
        </Link>
      ))}
    </div>
  );
}
