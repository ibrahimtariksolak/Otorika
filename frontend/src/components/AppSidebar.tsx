"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import {
  Car,
  ClipboardList,
  Columns3,
  Gauge,
  LogOut,
  MessageSquarePlus,
  Plus,
  ScanLine,
  Search,
  ShieldCheck,
  Stethoscope,
} from "lucide-react";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import type { Vehicle } from "@/types";

const PLATFORM_LINKS = [
  { href: "/dashboard", label: "Ana Sayfa", icon: Gauge },
  { href: "/vehicle-report", label: "Satın Alma Raporu", icon: ClipboardList },
  { href: "/diagnosis/quick", label: "Hızlı Teşhis", icon: Stethoscope },
  { href: "/chronic-issues", label: "Kronik Arızalar", icon: Search },
  { href: "/compare", label: "Karşılaştır", icon: Columns3 },
  { href: "/dtc", label: "Arıza Kodu", icon: ScanLine },
  { href: "/report-issue", label: "Arıza Bildir", icon: MessageSquarePlus },
];

/**
 * Uygulama kabuğunun sol kenar navigasyonu (tasarımda 248px).
 *
 * İki bölümden oluşur: sabit PLATFORM bağlantıları ve kullanıcının
 * araçlarını gösteren GARAJ. Garaj bölümü, aracı seçmek için ayrı bir
 * sayfaya gitmeyi gereksiz kılıyor — tasarımın bilinçli bir tercihi.
 */
export function AppSidebar() {
  const { user, token, logout } = useAuth();
  const pathname = usePathname();
  const [vehicles, setVehicles] = useState<Vehicle[]>([]);

  useEffect(() => {
    if (!token) return;
    api.listVehicles(token).then(setVehicles).catch(() => null);
  }, [token]);

  const initials = (user?.full_name ?? "")
    .split(" ")
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toLocaleUpperCase("tr"))
    .join("");

  return (
    <aside className="hidden print:hidden w-[248px] shrink-0 flex-col gap-7 border-r border-border bg-gradient-to-b from-surface-edge to-background px-4 py-6 lg:flex">
      <Link href="/" className="flex items-center gap-3 px-2">
        <span className="flex h-8 w-8 items-center justify-center rounded-[10px] bg-gradient-to-br from-brand-strong to-brand-deep font-display text-[15px] font-bold text-on-brand shadow-glow">
          O
        </span>
        <span className="font-display text-lg font-semibold">Otorika</span>
      </Link>

      <nav className="flex flex-col gap-1.5">
        <p className="overline px-2.5 pb-1.5">Platform</p>
        {PLATFORM_LINKS.map((link) => (
          <SidebarLink
            key={link.href}
            href={link.href}
            label={link.label}
            icon={link.icon}
            active={
              pathname === link.href ||
              (link.href !== "/dashboard" && pathname.startsWith(link.href))
            }
          />
        ))}
      </nav>

      <div className="flex min-h-0 flex-1 flex-col gap-1.5">
        <p className="overline px-2.5 pb-1.5">Garaj</p>
        <div className="flex min-h-0 flex-1 flex-col gap-1.5 overflow-y-auto">
          {vehicles.map((vehicle) => {
            const active = pathname.startsWith(`/vehicles/${vehicle.id}`);
            return (
              <Link
                key={vehicle.id}
                href={`/vehicles/${vehicle.id}`}
                className={`flex items-center gap-3 rounded-xl px-3 py-2.5 transition-all ${
                  active
                    ? "border border-brand/25 bg-brand/10 shadow-[inset_0_0_0_1px_rgba(0,227,160,0.06)]"
                    : "border border-transparent hover:bg-surface"
                }`}
              >
                <span
                  className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-[9px] ${
                    active ? "bg-brand/15 text-brand" : "bg-surface-raised text-foreground-muted"
                  }`}
                >
                  <Car size={14} />
                </span>
                <span className="min-w-0">
                  <span className="block truncate text-[12.5px] font-semibold">
                    {vehicle.model} · {vehicle.year}
                  </span>
                  <span className="block truncate text-[11px] text-foreground-dim">
                    {vehicle.mileage_km.toLocaleString("tr-TR")} km
                  </span>
                </span>
              </Link>
            );
          })}

          <Link
            href="/vehicles/new"
            className="flex items-center gap-3 rounded-xl px-3 py-2.5 text-foreground-muted transition-colors hover:text-foreground"
          >
            <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-[9px] border border-dashed border-border-strong">
              <Plus size={13} />
            </span>
            <span className="text-[12.5px]">Araç ekle</span>
          </Link>
        </div>
      </div>

      {user?.role === "admin" && (
        <Link
          href="/admin"
          className="flex items-center gap-3 rounded-xl bg-brand/10 px-3 py-2.5 text-sm font-medium text-brand transition-colors hover:bg-brand/15"
        >
          <ShieldCheck size={16} />
          Yönetici paneli
        </Link>
      )}

      <div className="flex items-center gap-3 border-t border-border px-2.5 pt-4">
        <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-surface-sunken text-[12.5px] font-bold text-foreground-secondary ring-1 ring-border-strong ring-offset-2 ring-offset-surface-edge">
          {initials || "?"}
        </span>
        <span className="min-w-0 flex-1">
          <span className="block truncate text-[12.5px] font-semibold">
            {user?.full_name}
          </span>
          <span className="block truncate text-[11px] text-foreground-dim">
            {user?.email}
          </span>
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
          className="rounded-md p-1.5 text-foreground-dim transition-colors hover:bg-danger/10 hover:text-danger"
        >
          <LogOut size={15} />
        </button>
      </div>
    </aside>
  );
}

function SidebarLink({
  href,
  label,
  icon: Icon,
  active,
}: {
  href: string;
  label: string;
  icon: React.ComponentType<{ size?: number }>;
  active: boolean;
}) {
  return (
    <Link
      href={href}
      className={`relative flex items-center gap-3 rounded-xl px-3 py-3 text-sm transition-all ${
        active
          ? "border border-brand/25 bg-brand/10 font-semibold text-brand shadow-[inset_0_0_0_1px_rgba(0,227,160,0.06)]"
          : "border border-transparent font-medium text-foreground-muted hover:bg-surface hover:text-foreground"
      }`}
    >
      {active && (
        <span className="absolute left-0 top-1/2 h-4 w-[3px] -translate-y-1/2 rounded-full bg-brand shadow-glow" />
      )}
      <span className="flex w-[18px] justify-center">
        <Icon size={16} />
      </span>
      {label}
    </Link>
  );
}

/**
 * Küçük ekranlarda sidebar gizlenir; aynı bağlantılar bu yatay şeritte
 * kaydırılabilir olarak sunulur. Tasarım 1440px için yapılmış, ama
 * uygulamanın dar ekranda kullanılamaz hale gelmemesi gerekiyor.
 */
export function MobileNavStrip() {
  const pathname = usePathname();
  return (
    <div className="flex gap-2 overflow-x-auto border-b border-border bg-surface-edge px-4 py-2.5 lg:hidden print:hidden">
      {PLATFORM_LINKS.map((link) => {
        const active =
          pathname === link.href ||
          (link.href !== "/dashboard" && pathname.startsWith(link.href));
        return (
          <Link
            key={link.href}
            href={link.href}
            className={`inline-flex shrink-0 items-center gap-1.5 rounded-full px-3 py-1.5 text-xs transition-colors ${
              active
                ? "bg-brand/10 font-semibold text-brand"
                : "text-foreground-muted hover:text-foreground"
            }`}
          >
            <link.icon size={13} />
            {link.label}
          </Link>
        );
      })}
    </div>
  );
}
