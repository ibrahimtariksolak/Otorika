import Link from "next/link";

export function Footer() {
  return (
    <footer className="print:hidden relative mt-auto border-t border-border">
      <div
        className="absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-brand/40 to-transparent"
        aria-hidden
      />
      <div className="mx-auto max-w-6xl px-6 py-10">
        <div className="flex flex-col md:flex-row items-center justify-between gap-4 text-sm text-foreground-muted">
          <p>© {new Date().getFullYear()} Otorika</p>
          <div className="flex flex-wrap items-center justify-center gap-x-6 gap-y-2">
            <Link
              href="/vehicle-report"
              className="hover:text-foreground transition-colors"
            >
              Satın alma raporu
            </Link>
            <Link
              href="/diagnosis/quick"
              className="hover:text-foreground transition-colors"
            >
              Hızlı teşhis
            </Link>
            <Link
              href="/chronic-issues"
              className="hover:text-foreground transition-colors"
            >
              Kronik arızalar
            </Link>
            <Link href="/compare" className="hover:text-foreground transition-colors">
              Karşılaştır
            </Link>
            <Link href="/dtc" className="hover:text-foreground transition-colors">
              Arıza kodu
            </Link>
            <Link href="/login" className="hover:text-foreground transition-colors">
              Giriş yap
            </Link>
          </div>
        </div>

        {/*
          Sorumluluk sınırı: uygulama bir ön bilgilendirme aracı, teşhis
          otoritesi değil. Bunu görünür bir yerde söylemek hem dürüstlük
          hem de yanlış teşhis sorumluluğuna karşı temel bir önlem.
        */}
        <p className="mt-6 border-t border-border pt-5 text-xs leading-relaxed text-foreground-muted">
          Otorika&apos;da sunulan bilgiler ön bilgilendirme amaçlıdır ve yetkili
          serviste yapılacak fiziksel muayenenin yerini tutmaz. Kronik arıza
          kayıtları kamuya açık kaynaklardan ve kullanıcı bildirimlerinden
          derlenmiştir; belirli bir aracın kesin durumunu göstermez.
        </p>
      </div>
    </footer>
  );
}
