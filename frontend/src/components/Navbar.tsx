import Link from "next/link";
import { Gauge } from "lucide-react";

export function Navbar() {
  return (
    <header className="border-b border-border bg-surface/80 backdrop-blur sticky top-0 z-40">
      <div className="mx-auto max-w-6xl px-6 h-16 flex items-center justify-between">
        <Link href="/" className="flex items-center gap-2 font-semibold text-lg">
          <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand text-white">
            <Gauge size={18} />
          </span>
          OtoIQ
        </Link>

        <nav className="hidden md:flex items-center gap-8 text-sm text-foreground-muted">
          <Link href="/#modules" className="hover:text-foreground transition-colors">
            Özellikler
          </Link>
          <Link href="/chronic-issues" className="hover:text-foreground transition-colors">
            Kronik arızalar
          </Link>
          <Link href="/#how" className="hover:text-foreground transition-colors">
            Nasıl çalışır
          </Link>
        </nav>

        <div className="flex items-center gap-3">
          <Link
            href="/login"
            className="text-sm font-medium text-foreground-muted hover:text-foreground transition-colors"
          >
            Giriş yap
          </Link>
          <Link
            href="/register"
            className="text-sm font-medium bg-brand text-white px-4 py-2 rounded-lg hover:bg-brand-strong transition-colors"
          >
            Ücretsiz başla
          </Link>
        </div>
      </div>
    </header>
  );
}
