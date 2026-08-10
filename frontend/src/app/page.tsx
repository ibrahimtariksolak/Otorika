import Link from "next/link";
import { DatabaseStatsBadge } from "@/components/DatabaseStatsBadge";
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
      "Arızanı anlat; olası nedenler, aciliyet seviyesi ve tahmini maliyet aralığı için bir ön değerlendirme al. Sonuç, o araca ait kronik arıza kayıtlarıyla birlikte sunulur.",
    href: "/register",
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
        <section className="mx-auto max-w-6xl px-6 pt-20 pb-24 md:pt-28 md:pb-32">
          <div className="max-w-2xl">
            <FadeIn>
              <DatabaseStatsBadge />
            </FadeIn>
            <FadeIn delay={0.08}>
              <h1 className="mt-6 text-4xl md:text-5xl font-semibold tracking-tight leading-tight">
                Kötü sürprizlerle karşılaşmadan önce öğren.
              </h1>
            </FadeIn>
            <FadeIn delay={0.16}>
              <p className="mt-5 text-lg text-foreground-muted leading-relaxed">
                OtoIQ; ikinci el alırken aracın bilinen kronik arızalarını, arıza
                kodlarının ne anlama geldiğini ve bakım geçmişini tek yerde
                toplar. Her kaydın kaynağı ve kaç bildirime dayandığı görünür.
              </p>
            </FadeIn>
            <FadeIn delay={0.24}>
              <div className="mt-8 flex flex-wrap items-center gap-4">
                {/* Ana eylem artık kayıt değil, ürünü hemen denemek:
                    satın alma raporu hesap gerektirmiyor ve uygulamanın
                    değerini ilk saniyede gösteren ekran o. */}
                <Link
                  href="/vehicle-report"
                  className="group inline-flex items-center gap-2 bg-brand text-on-brand font-medium px-6 py-3 rounded-lg hover:bg-brand-strong transition-colors"
                >
                  Ücretsiz rapor al
                  <ArrowRight
                    size={16}
                    className="transition-transform group-hover:translate-x-1"
                  />
                </Link>
                <Link
                  href="/chronic-issues"
                  className="inline-flex items-center gap-2 font-medium px-6 py-3 rounded-lg border border-border hover:border-brand transition-colors"
                >
                  Kronik arızaları keşfet
                </Link>
              </div>
            </FadeIn>
          </div>
        </section>

        {/* Modules */}
        <section id="modules" className="border-t border-border bg-surface">
          <div className="mx-auto max-w-6xl px-6 py-20">
            <FadeIn>
              <h2 className="text-2xl md:text-3xl font-semibold tracking-tight">
                Aracın için ihtiyacın olan her şey, tek platformda
              </h2>
            </FadeIn>
            <Stagger onScroll className="mt-10 grid gap-6 md:grid-cols-3">
              {modules.map((m) => (
                <StaggerItem key={m.title}>
                  <Link href={m.href} className="block h-full">
                    <HoverLift className="h-full rounded-2xl border border-border bg-background p-6 hover:border-brand transition-colors">
                      <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-brand/10 text-brand">
                        <m.icon size={20} />
                      </span>
                      <h3 className="mt-5 font-medium text-lg">{m.title}</h3>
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
        <section id="how" className="mx-auto max-w-6xl px-6 py-20">
          <FadeIn onScroll>
            <h2 className="text-2xl md:text-3xl font-semibold tracking-tight">
              Nasıl çalışır
            </h2>
          </FadeIn>
          <Stagger onScroll className="mt-10 grid gap-8 md:grid-cols-3">
            {steps.map((s, i) => (
              <StaggerItem key={s.title}>
                <span className="flex h-9 w-9 items-center justify-center rounded-full bg-foreground text-background text-sm font-medium">
                  {i + 1}
                </span>
                <h3 className="mt-4 font-medium">{s.title}</h3>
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
              <div className="rounded-2xl border border-brand/30 bg-surface px-8 py-12 md:px-14 md:py-16 flex flex-col md:flex-row items-start md:items-center justify-between gap-8">
                <div>
                  <span className="inline-flex items-center gap-1.5 text-xs font-medium text-foreground-muted">
                    <ShieldCheck size={14} />
                    Kaynağı gösterilen kayıtlarla çalışır
                  </span>
                  <h2 className="mt-3 text-2xl md:text-3xl font-semibold tracking-tight max-w-md">
                    Aracının sağlık pasaportunu şimdi oluştur
                  </h2>
                </div>
                <Link
                  href="/register"
                  className="group inline-flex items-center gap-2 bg-brand text-on-brand font-medium px-6 py-3 rounded-lg hover:bg-brand-strong transition-colors shrink-0"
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
