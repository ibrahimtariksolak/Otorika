"use client";

import Link from "next/link";
import { Car, Gauge, LogOut, ShieldCheck } from "lucide-react";
import { useAuth } from "@/lib/auth-context";

const PUBLIC_LINKS = [
  { href: "/vehicle-report", label: "Satın alma raporu" },
  { href: "/diagnosis/quick", label: "Hızlı teşhis" },
  { href: "/chronic-issues", label: "Kronik arızalar" },
  { href: "/compare", label: "Karşılaştır" },
  { href: "/dtc", label: "Arıza kodu" },
];

/**
 * Herkese açık sayfaların üst menüsü.
 *
 * Oturum farkındadır: giriş yapmış kullanıcı bu sayfalarda da kendi
 * hesabını görür. Aksi halde kullanıcı ana sayfadan rapor sayfasına
 * geçtiğinde "Giriş yap" butonunu görüp çıkış yaptığını sanıyordu --
 * oysa oturum bozulmuyordu, yalnızca menü bunu bilmiyordu.
 */
export function Navbar() {
  const { user, isAuthenticated, loading, logout } = useAuth();

  return (
    <header className="print:hidden border-b border-border bg-surface/80 backdrop-blur sticky top-0 z-40">
      <div className="mx-auto max-w-6xl px-6 h-16 flex items-center justify-between gap-4">
        <Link href="/" className="flex items-center gap-2 font-semibold text-lg shrink-0">
          <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-brand-strong to-brand-deep text-on-brand shadow-glow">
            <Gauge size={18} />
          </span>
          Otorika
        </Link>

        <nav className="hidden md:flex items-center gap-7 text-sm text-foreground-muted">
          {PUBLIC_LINKS.map((link) => (
            <Link
              key={link.href}
              href={link.href}
              className="hover:text-foreground transition-colors"
            >
              {link.label}
            </Link>
          ))}
        </nav>

        <div className="flex items-center gap-3">
          {/* Oturum durumu çözülene kadar hiçbir şey göstermiyoruz --
              yoksa sayfa açılışında bir an "Giriş yap" görünüp sonra
              kullanıcı adına dönüyor, bu da çıkış yapılmış izlenimi veriyor. */}
          {loading ? null : isAuthenticated ? (
            <>
              {/* Yönetici girişi her sayfadan erişilebilir olmalı; yalnızca
                  "Araçlarım" altından ulaşılması, yönetim işini kullanıcı
                  akışının içine gömüyordu. */}
              {user?.role === "admin" && (
                <Link
                  href="/admin"
                  className="inline-flex items-center gap-1.5 rounded-lg bg-brand/10 px-2.5 py-1.5 text-sm font-medium text-brand transition-colors hover:bg-brand/15"
                >
                  <ShieldCheck size={15} />
                  <span className="hidden sm:inline">Yönetici</span>
                </Link>
              )}
              <Link
                href="/dashboard"
                className="inline-flex items-center gap-1.5 text-sm font-medium text-foreground-muted hover:text-foreground transition-colors"
              >
                <Car size={15} />
                <span className="hidden sm:inline">Araçlarım</span>
              </Link>
              {user && (
                <span className="hidden lg:inline text-sm text-foreground-muted">
                  {user.full_name}
                </span>
              )}
              <button
                onClick={() => {
                  // Sert yönlendirme: bkz. AppSidebar.tsx'teki aynı
                  // gerekçe (istemci taraflı push, AuthGuard'lı
                  // sayfalarda /login'e yönlendirmeyle yarışabiliyor).
                  logout();
                  window.location.href = "/";
                }}
                className="inline-flex items-center gap-1.5 text-sm text-foreground-muted hover:text-foreground transition-colors"
              >
                <LogOut size={15} />
                <span className="hidden sm:inline">Çıkış</span>
              </button>
            </>
          ) : (
            <>
              <Link
                href="/login"
                className="text-sm font-medium text-foreground-muted hover:text-foreground transition-colors"
              >
                Giriş yap
              </Link>
              <Link
                href="/register"
                className="text-sm font-bold bg-gradient-to-b from-brand-strong to-brand text-on-brand px-4 py-2 rounded-lg shadow-glow transition-all hover:shadow-glow-lg"
              >
                Ücretsiz başla
              </Link>
            </>
          )}
        </div>
      </div>
    </header>
  );
}
