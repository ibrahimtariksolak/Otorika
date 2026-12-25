"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useAuth } from "@/lib/auth-context";
import { Wordmark } from "@/components/Logo";

export const PUBLIC_LINKS = [
  { href: "/vehicle-report", label: "Satın alma raporu" },
  { href: "/chronic-issues", label: "Kronik arızalar" },
  { href: "/compare", label: "Karşılaştır" },
  { href: "/dtc", label: "Arıza kodları" },
];

/**
 * Herkese açık sayfaların üst menüsü.
 *
 * Oturum farkındadır: giriş yapmış kullanıcı bu sayfalarda da kendi
 * hesabını görür. Aksi halde kullanıcı ana sayfadan rapor sayfasına
 * geçtiğinde "Giriş yap" butonunu görüp çıkış yaptığını sanıyordu --
 * oysa oturum bozulmuyordu, yalnızca menü bunu bilmiyordu.
 *
 * Yapışkan değil ve bulanık cam efekti yok: içerik okunurken menünün
 * üstte asılı kalması bir rapor sayfasında yer kaplamaktan öte iş görmüyor.
 */
export function Navbar() {
  const { user, isAuthenticated, loading, logout } = useAuth();
  const pathname = usePathname();

  return (
    <header className="print:hidden border-b border-border bg-surface">
      <div className="mx-auto flex h-14 max-w-6xl items-center justify-between gap-6 px-5">
        <Link href="/" className="shrink-0 text-ink" aria-label="Otorika ana sayfa">
          <Wordmark className="h-[15px] w-auto" />
        </Link>

        <nav className="hidden items-center gap-6 text-sm md:flex">
          {PUBLIC_LINKS.map((link) => {
            const active = pathname.startsWith(link.href);
            return (
              <Link
                key={link.href}
                href={link.href}
                aria-current={active ? "page" : undefined}
                className={
                  active
                    ? "font-medium text-foreground underline decoration-mark decoration-2 underline-offset-[19px]"
                    : "text-foreground-muted transition-colors hover:text-foreground"
                }
              >
                {link.label}
              </Link>
            );
          })}
        </nav>

        <div className="flex items-center gap-4 text-sm">
          {/* Oturum durumu çözülene kadar hiçbir şey göstermiyoruz --
              yoksa sayfa açılışında bir an "Giriş yap" görünüp sonra
              kullanıcı adına dönüyor, bu da çıkış yapılmış izlenimi veriyor. */}
          {loading ? null : isAuthenticated ? (
            <>
              {user?.role === "admin" && (
                <Link href="/admin" className="text-foreground-muted hover:text-foreground">
                  Yönetim
                </Link>
              )}
              <Link href="/dashboard" className="font-medium text-foreground hover:underline">
                Garajım
              </Link>
              <button
                onClick={() => {
                  // Sert yönlendirme: bkz. AppSidebar.tsx'teki aynı
                  // gerekçe (istemci taraflı push, AuthGuard'lı
                  // sayfalarda /login'e yönlendirmeyle yarışabiliyor).
                  logout();
                  window.location.href = "/";
                }}
                className="text-foreground-muted hover:text-foreground"
              >
                Çıkış
              </button>
            </>
          ) : (
            <>
              <Link href="/login" className="text-foreground-muted hover:text-foreground">
                Giriş
              </Link>
              <Link
                href="/register"
                className="rounded-lg border border-primary-edge bg-primary px-3 py-1.5 font-medium text-on-primary transition-colors hover:bg-primary-hover"
              >
                Hesap aç
              </Link>
            </>
          )}
        </div>
      </div>

      {/* Dar ekranda bağlantılar ikinci satırda, yatay kaydırılabilir. */}
      <nav className="flex gap-5 overflow-x-auto border-t border-border px-5 py-2 text-sm md:hidden">
        {PUBLIC_LINKS.map((link) => (
          <Link
            key={link.href}
            href={link.href}
            className={
              pathname.startsWith(link.href)
                ? "shrink-0 font-medium text-foreground"
                : "shrink-0 text-foreground-muted"
            }
          >
            {link.label}
          </Link>
        ))}
      </nav>
    </header>
  );
}
