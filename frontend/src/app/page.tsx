import Link from "next/link";
import {
  Stethoscope,
  Database,
  LineChart,
  ShieldCheck,
  ArrowRight,
  Sparkles,
} from "lucide-react";
import { Navbar } from "@/components/Navbar";
import { Footer } from "@/components/Footer";
import { FadeIn, Stagger, StaggerItem } from "@/components/motion/FadeIn";
import { HoverLift } from "@/components/motion/HoverLift";

const modules = [
  {
    icon: Stethoscope,
    title: "AI destekli arıza teşhisi",
    description:
      "Arızanı anlat, yapay zeka olası nedenleri, aciliyet seviyesini ve tahmini maliyet aralığını çıkarır. Teşhis, gerçek veritabanı kayıtlarıyla desteklenir — halüsinasyon değil, kanıta dayalı sonuç.",
  },
  {
    icon: Database,
    title: "Kronik arıza veritabanı",
    description:
      "Marka/model/motor koduna göre bilinen, doğrulanmış kronik arızaları keşfet. Semantik arama ile tarif ettiğin belirtiye en yakın kayıtları bul.",
  },
  {
    icon: LineChart,
    title: "İkinci el değerleme",
    description:
      "İlan fiyatının piyasa tahminine göre sapmasını ve kronik arıza riskini gör — araç alırken gözün açık olsun.",
  },
];

const steps = [
  {
    title: "Aracını ekle",
    description: "Marka, model, motor kodu ve kilometre bilgisini gir.",
  },
  {
    title: "Belirtiyi tarif et",
    description: "Yaşadığın sorunu kendi cümlelerinle anlat.",
  },
  {
    title: "Teşhisi ve riski gör",
    description: "AI teşhisi, aciliyet seviyesi ve varsa kronik arıza eşleşmesi anında önünde.",
  },
];

export default function Home() {
  return (
    <>
      <Navbar />
      <main className="flex-1">
        {/* Hero */}
        <section className="mx-auto max-w-6xl px-6 pt-20 pb-24 md:pt-28 md:pb-32">
          <div className="max-w-2xl">
            <FadeIn>
              <span className="inline-flex items-center gap-1.5 text-xs font-medium text-brand bg-brand/10 px-3 py-1 rounded-full">
                <Sparkles size={13} />
                RAG destekli AI teşhis motoru
              </span>
            </FadeIn>
            <FadeIn delay={0.08}>
              <h1 className="mt-6 text-4xl md:text-5xl font-semibold tracking-tight leading-tight">
                Aracının arızasını dakikalar içinde anla.
              </h1>
            </FadeIn>
            <FadeIn delay={0.16}>
              <p className="mt-5 text-lg text-foreground-muted leading-relaxed">
                OtoIQ, belirtilerini bilinen kronik arıza kayıtlarıyla karşılaştırıp
                yapay zeka ile birlikte değerlendiren, ikinci el araç riskini de
                gözler önüne seren tek platform.
              </p>
            </FadeIn>
            <FadeIn delay={0.24}>
              <div className="mt-8 flex flex-wrap items-center gap-4">
                <Link
                  href="/register"
                  className="group inline-flex items-center gap-2 bg-brand text-white font-medium px-6 py-3 rounded-lg hover:bg-brand-strong transition-colors"
                >
                  Ücretsiz başla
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
                Tek platform, üç güçlü modül
              </h2>
            </FadeIn>
            <Stagger className="mt-10 grid gap-6 md:grid-cols-3">
              {modules.map((m) => (
                <StaggerItem key={m.title}>
                  <HoverLift className="h-full rounded-2xl border border-border bg-background p-6">
                    <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-brand/10 text-brand">
                      <m.icon size={20} />
                    </span>
                    <h3 className="mt-5 font-medium text-lg">{m.title}</h3>
                    <p className="mt-2 text-sm text-foreground-muted leading-relaxed">
                      {m.description}
                    </p>
                  </HoverLift>
                </StaggerItem>
              ))}
            </Stagger>
          </div>
        </section>

        {/* How it works */}
        <section id="how" className="mx-auto max-w-6xl px-6 py-20">
          <FadeIn>
            <h2 className="text-2xl md:text-3xl font-semibold tracking-tight">
              Nasıl çalışır
            </h2>
          </FadeIn>
          <Stagger className="mt-10 grid gap-8 md:grid-cols-3">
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
            <FadeIn>
              <div className="rounded-2xl bg-foreground text-background px-8 py-12 md:px-14 md:py-16 flex flex-col md:flex-row items-start md:items-center justify-between gap-8">
                <div>
                  <span className="inline-flex items-center gap-1.5 text-xs font-medium text-background/70">
                    <ShieldCheck size={14} />
                    Kanıta dayalı, denetlenebilir teşhis
                  </span>
                  <h2 className="mt-3 text-2xl md:text-3xl font-semibold tracking-tight max-w-md">
                    Aracının sağlık pasaportunu şimdi oluştur
                  </h2>
                </div>
                <Link
                  href="/register"
                  className="group inline-flex items-center gap-2 bg-background text-foreground font-medium px-6 py-3 rounded-lg hover:opacity-90 transition-opacity shrink-0"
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
