import Link from "next/link";
import { DatabaseStatsBadge } from "@/components/DatabaseStatsBadge";
import { ShaderBackground } from "@/components/ShaderBackground";
import { SpotlightCta } from "@/components/ui/SpotlightCta";
import { LatestNews } from "@/components/news/LatestNews";
import {
  Stethoscope,
  Database,
  ShieldCheck,
  ArrowRight,
  ClipboardList,
  ScanLine,
  Wrench,
} from "lucide-react";
import { GuestOnly } from "@/components/AuthRedirect";
import { Navbar } from "@/components/Navbar";
import { Footer } from "@/components/Footer";
import { FadeIn, Stagger, StaggerItem } from "@/components/motion/FadeIn";
import { HoverLift } from "@/components/motion/HoverLift";

const modules = [
  {
    icon: ClipboardList,
    title: "Satın alma öncesi rapor",
    description:
      "Almayı düşündüğün aracın bilinen kronik arızalarını sistemlere ayrılmış hâlde, kaçının senin motoruna ait olduğunu, satıcıya soracağın soruları ve kontrol listesini tek ekranda gör.",
    href: "/vehicle-report",
  },
  {
    icon: Stethoscope,
    title: "AI destekli arıza teşhisi",
    description:
      "Arızanı anlat; olası nedenler, aciliyet seviyesi ve tahmini maliyet aralığı için bir ön değerlendirme al. Hesap gerekmez; sonuç o araca ait kronik arıza kayıtlarıyla birlikte sunulur.",
    // Eskiden /register'a gidiyordu: kullanıcı teşhisi görmeden önce
    // hesap açmak zorundaydı. Hızlı teşhis girişsiz çalışıyor.
    href: "/diagnosis/quick",
  },
  {
    icon: Database,
    title: "Kronik arıza veritabanı",
    description:
      "Marka, model ve motor koduna göre bilinen kronik arızaları incele. Her kaydın kaynağı ve kaç bildirime dayandığı açıkça görünür.",
    href: "/chronic-issues",
  },
  {
    icon: ScanLine,
    title: "Arıza kodu sözlüğü",
    description:
      "OBD cihazının okuduğu kodu (ör. P0299) gir; ne anlama geldiğini, olası nedenlerini ve o araçta bilinen kronik arızalarla eşleşmesini gör.",
    href: "/dtc",
  },
  {
    icon: Wrench,
    title: "Bakım ve gider takibi",
    description:
      "Yapılan bakımları, değişen parçaları ve masrafları kaydet. Satarken tam bakım geçmişi güçlü bir satış argümanı olur.",
    href: "/register",
  },
];
// "İkinci el değerleme" kartı KALDIRILDI.
//
// Var olmayan bir özelliği tanıtıyordu: arkasındaki modül (fiyat tahmini +
// risk skoru) alembic 0009 ile silindi. Silinme sebebi de zaten burada
// vaat edilen şeyin yapılamamasıydı -- "piyasa tahmini" gerçek ilan verisi
// ister, elimizde yok; eski kod her araca aynı sabit tabanı veriyordu.
//
// Olmayan bir özelliği tanıtmak, "veri yok"u "sorun yok" diye sunmaktan
// daha kötüdür: kullanıcı kaydolduktan sonra bulamayacağı bir şey için
// kaydoluyor. Modül geri gelirse kart da geri gelir.

const steps = [
  {
    title: "Araç bilgisini gir",
    description:
      "Marka, model ve motor kodu. Motor kodu önemli — aynı modelin dizeli ile benzinlisi farklı arızalar yaşar.",
  },
  {
    title: "Raporu incele",
    description:
      "Bilinen kronik arızalar sistemlere ayrılmış hâlde, kaç kayda dayandığı, satıcıya soracağın sorular ve kontrol listesi.",
  },
  {
    title: "Bilerek karar ver",
    description:
      "Onarım maliyetlerini pazarlık payı olarak kullan ya da uzak dur. Ekspertizden önce ne arayacağını bil.",
  },
];

export default function Home() {
  return (
    <>
      {/* Giris yapmis kullanici burada isi olmadigi icin panele gonderilir.
          Sayfanin kendisi SUNUCU BILESENI olarak kaliyor -- tanitim sayfasi
          arama motorlarinca goruldugu icin SSR'i feda etmiyoruz; yalnizca
          bu kucuk istemci bileseni yonlendirmeyi yapiyor. */}
      <GuestOnly />
      <Navbar />
      <main className="flex-1">
        {/* Hero */}
        <section className="relative h-[calc(100svh-4rem)] min-h-[600px] max-h-[860px] overflow-hidden">
          <div className="absolute inset-0">
            <ShaderBackground />
          </div>
          {/* Canvasın üstten/alttan sayfanın koyu zeminine yumuşak geçişi
              -- merkez karartması artık shader'ın kendi vinyetinde (bkz.
              ShaderBackground), metnin kontrastı dönme animasyonundan
              bağımsız olarak hep sağlam kalıyor. */}
          <div
            aria-hidden
            className="pointer-events-none absolute inset-0 bg-gradient-to-b from-background/40 via-transparent to-background"
          />

          <div className="relative z-10 flex h-full flex-col items-center justify-center px-6 text-center">
            <FadeIn>
              <DatabaseStatsBadge />
            </FadeIn>
            <FadeIn delay={0.08}>
              <h1 className="font-display mt-6 max-w-3xl text-4xl font-bold leading-[1.05] tracking-tight sm:text-5xl lg:text-6xl">
                Kötü sürprizlerle karşılaşmadan önce öğren.
              </h1>
            </FadeIn>
            <FadeIn delay={0.16}>
              <p className="mt-5 max-w-xl text-base text-foreground-muted leading-relaxed md:text-lg">
                Otorika; ikinci el alırken aracın bilinen kronik arızalarını, arıza
                kodlarının ne anlama geldiğini ve bakım geçmişini tek yerde
                toplar. Her kaydın kaynağı ve kaç bildirime dayandığı görünür.
              </p>
            </FadeIn>
            <FadeIn delay={0.24}>
              <div className="mt-8 flex flex-wrap items-center justify-center gap-4">
                {/* Ana eylem artık kayıt değil, ürünü hemen denemek:
                    satın alma raporu hesap gerektirmiyor ve uygulamanın
                    değerini ilk saniyede gösteren ekran o. */}
                <SpotlightCta href="/vehicle-report" variant="primary">
                  Ücretsiz rapor al
                  <ArrowRight
                    size={16}
                    className="transition-transform group-hover:translate-x-1"
                  />
                </SpotlightCta>
                <SpotlightCta href="/chronic-issues" variant="secondary">
                  Kronik arızaları keşfet
                </SpotlightCta>
              </div>
            </FadeIn>
            <FadeIn delay={0.3}>
              <p className="mt-6 flex items-center gap-1.5 text-xs text-foreground-dim">
                <ShieldCheck size={13} className="shrink-0" />
                NHTSA ve DVSA kaynaklı, kaynağı her kayıtta gösterilen veriler
              </p>
            </FadeIn>
          </div>
        </section>

        {/* Modules */}
        <section id="modules" className="border-t border-border bg-surface">
          <div className="mx-auto max-w-6xl px-6 py-20">
            <FadeIn>
              <h2 className="font-display text-2xl md:text-3xl font-semibold tracking-tight">
                Aracın için ihtiyacın olan her şey, tek platformda
              </h2>
            </FadeIn>
            <Stagger onScroll className="mt-10 grid gap-6 md:grid-cols-3">
              {modules.map((m) => (
                <StaggerItem key={m.title}>
                  <Link href={m.href} className="block h-full">
                    <HoverLift className="card h-full p-6 hover:shadow-lg">
                      <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br from-brand/25 to-brand/5 text-brand ring-1 ring-brand/15">
                        <m.icon size={20} />
                      </span>
                      <h3 className="mt-5 font-display font-semibold text-lg">{m.title}</h3>
                      <p className="mt-2 text-sm text-foreground-muted leading-relaxed">
                        {m.description}
                      </p>
                    </HoverLift>
                  </Link>
                </StaggerItem>
              ))}
            </Stagger>
          </div>
        </section>

        {/* How it works */}
        <LatestNews />

        <section id="how" className="mx-auto max-w-6xl px-6 py-20">
          <FadeIn onScroll>
            <h2 className="font-display text-2xl md:text-3xl font-semibold tracking-tight">
              Nasıl çalışır
            </h2>
          </FadeIn>
          <Stagger onScroll className="mt-10 grid gap-8 md:grid-cols-3">
            {steps.map((s, i) => (
              <StaggerItem key={s.title}>
                <span className="font-display flex h-9 w-9 items-center justify-center rounded-full bg-foreground text-background text-sm font-bold shadow-md">
                  {i + 1}
                </span>
                <h3 className="mt-4 font-display font-semibold">{s.title}</h3>
                <p className="mt-2 text-sm text-foreground-muted leading-relaxed">
                  {s.description}
                </p>
              </StaggerItem>
            ))}
          </Stagger>
        </section>

        {/* CTA */}
        <section className="border-t border-border">
          <div className="mx-auto max-w-6xl px-6 py-20">
            <FadeIn onScroll>
              {/* Kart, sayfanın koyu paletinde kalır: eskiden `bg-foreground`
                  kullanılıyordu ve karanlık temada bembeyaz bir blok olarak
                  öne fırlıyordu. Marka rengiyle ince bir çerçeve, aynı vurguyu
                  palete uyumlu şekilde verir. */}
              <div className="relative overflow-hidden rounded-2xl border border-brand/30 bg-surface px-8 py-12 shadow-lg md:px-14 md:py-16 flex flex-col md:flex-row items-start md:items-center justify-between gap-8">
                <div
                  className="pointer-events-none absolute -right-24 -top-24 h-64 w-64 rounded-full bg-brand/10 blur-3xl"
                  aria-hidden
                />
                <div className="relative">
                  <span className="inline-flex items-center gap-1.5 text-xs font-medium text-foreground-muted">
                    <ShieldCheck size={14} />
                    Kaynağı gösterilen kayıtlarla çalışır
                  </span>
                  <h2 className="mt-3 font-display text-2xl md:text-3xl font-semibold tracking-tight max-w-md">
                    Aracının sağlık pasaportunu şimdi oluştur
                  </h2>
                </div>
                <Link
                  href="/register"
                  className="group relative inline-flex items-center gap-2 bg-gradient-to-b from-brand-strong to-brand text-on-brand font-bold px-6 py-3 rounded-lg shadow-glow transition-all hover:shadow-glow-lg shrink-0"
                >
                  Ücretsiz hesap oluştur
                  <ArrowRight
                    size={16}
                    className="transition-transform group-hover:translate-x-1"
                  />
                </Link>
              </div>
            </FadeIn>
          </div>
        </section>
      </main>
      <Footer />
    </>
  );
}
