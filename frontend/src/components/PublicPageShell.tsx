"use client";

import type { ReactNode } from "react";
import { useAuth } from "@/lib/auth-context";
import { Navbar } from "@/components/Navbar";
import { Footer } from "@/components/Footer";
import { AppShellChrome } from "@/components/AppShell";

interface PublicPageShellProps {
  children: ReactNode;
  title?: string;
  subtitle?: string;
  action?: ReactNode;
}

/**
 * Hesap gerektirmeyen ama sidebar'daki PLATFORM bağlantılarında da duran
 * sayfalar için (satın alma raporu, kronik arıza veritabanı, arıza kodu).
 *
 * NEDEN: Bu sayfalar oturumsuz da çalışır, o yüzden `AppShell` (AuthGuard
 * ile /login'e atar) kullanamazlar. Ama eskiden hep herkese açık Navbar/
 * Footer düzenindeydiler -- oturum açmış kullanıcı kenar çubuğundan bu
 * bağlantıya tıkladığında kenar çubuğu KAYBOLUYOR, sanki uygulamadan
 * çıkmış gibi hissettiriyordu. `token` varsa aynı uygulama kabuğunda
 * (AppShellChrome) kal, yoksa herkese açık düzeni göster.
 *
 * `token`'a bakar, `isAuthenticated`'e DEĞİL -- localStorage'dan ilk
 * render'da okunur, /auth/me turunu beklemez (bkz. `AuthRedirect.tsx`).
 */
export function PublicPageShell({
  children,
  title,
  subtitle,
  action,
}: PublicPageShellProps) {
  const { token } = useAuth();

  if (token) {
    return (
      <AppShellChrome title={title} subtitle={subtitle} action={action}>
        {children}
      </AppShellChrome>
    );
  }

  return (
    <>
      <Navbar />
      <main className="flex-1">{children}</main>
      <Footer />
    </>
  );
}
