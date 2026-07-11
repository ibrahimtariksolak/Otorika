import Link from "next/link";

export function Footer() {
  return (
    <footer className="border-t border-border mt-auto">
      <div className="mx-auto max-w-6xl px-6 py-10 flex flex-col md:flex-row items-center justify-between gap-4 text-sm text-foreground-muted">
        <p>© {new Date().getFullYear()} OtoIQ. Portfolyo projesi.</p>
        <div className="flex items-center gap-6">
          <Link href="/chronic-issues" className="hover:text-foreground transition-colors">
            Kronik arıza veritabanı
          </Link>
          <Link href="/login" className="hover:text-foreground transition-colors">
            Giriş yap
          </Link>
        </div>
      </div>
    </footer>
  );
}
