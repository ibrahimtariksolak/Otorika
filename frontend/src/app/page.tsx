import Link from "next/link";
import { ArrowUpRight } from "lucide-react";
import { DatabaseStatsBadge } from "@/components/DatabaseStatsBadge";
import { LatestNews } from "@/components/news/LatestNews";
import { GuestOnly } from "@/components/AuthRedirect";
import { HomeLookup } from "@/components/HomeLookup";
import { WavesBackground } from "@/components/WavesBackground";
import { Navbar } from "@/components/Navbar";
import { Footer } from "@/components/Footer";

const REPO_URL = "https://github.com/ibrahimtariksolak/otorika";

/*
  Ana sayfa bir tanıtım sayfası değil, bir araç sorgusu.

  Önceki sürüm "hero + üç özellik kartı + nasıl çalışır + CTA" kalıbıydı:
  dönen bir shader arka plan, "AI destekli teşhis" kartı, her şeyin
  yanında simge. Ürünün asıl farkı -- ne YAPMADIĞI (puan yok, baseline'sız
  oran yok, "veri yok" ≠ "sorun yok") -- hiçbir yerde yazmıyordu. Şimdi
  sayfa üç şey söylüyor: aracını sor, raporda ne var, neye güvenip neye
  güvenmemen gerektiği.
*/

const REPORT_CONTENTS = [
  {
    title: "Sistem bazlı kronik arıza kayıtları",
    text: "Motor, şanzıman, elektrik, fren… Her kaydın kaynağı ve kaçının senin motor koduna ait olduğu ayrı ayrı yazar.",
  },
  {
    title: "Resmî muayene oranları, kıyasıyla",
    text: "İngiltere muayene (MOT) sonuçlarından, o modelin aynı yaştaki tüm araçlara göre nerede saptığı. Kıyassız oran gösterilmez.",
  },
  {
    title: "Satıcıya sorular ve kontrol listesi",
    text: "Kayıtlardan türetilmiş sorular ve yazdırıp ekspertize götürebileceğin bir liste.",
  },
];

const PRINCIPLES = [
  {
    title: "Puan vermiyoruz.",
    text: "Şikâyet sayısı bir kesrin yalnızca payı; yolda kaç araç olduğunu bilmiyoruz. Bir skor, güvenilirliği değil satış hacmini ölçerdi.",
  },
  {
    title: "Kıyassız oran yayınlamıyoruz.",
    text: "\"%18 fren kusuru\" tek başına anlamsız. Her muayene oranının yanında aynı yaştaki tüm araçların oranı durur.",
  },
  {
    title: "\"Veri yok\" demek \"sorun yok\" demek değil.",
    text: "Bir modelde kayıt yoksa rapor bunu açıkça söyler; boş bir sayfayı temiz bir sonuç gibi göstermez.",
  },
  {
    title: "Ölçmediğimizi ölçmüş gibi sunmuyoruz.",
    text: "Muayene motora ve şanzımana bakmaz. Rapor bu sistemler için muayene verisi olmadığını yazar.",
  },
];

const TOOLS = [
  {
    href: "/dtc",
    title: "Arıza kodları",
    text: "OBD cihazının okuduğu kodun (P0299, U0100…) Türkçe anlamı ve olası nedenleri.",
  },
  {
    href: "/compare",
    title: "Karşılaştır",
    text: "İki ya da üç modeli sistem sistem yan yana. Kazanan ilan edilmez.",
  },
  {
    href: "/chronic-issues",
    title: "Kronik arıza veritabanı",
    text: "Marka, model ve motora göre tüm kayıtlar, kaynaklarıyla.",
  },
];

export default function Home() {
  return (
    <>
      {/* Giris yapmis kullanici burada isi olmadigi icin panele gonderilir.
          Sayfanin kendisi SUNUCU BILESENI olarak kaliyor -- arama motorlari
          icin SSR'i feda etmiyoruz; yalnizca bu kucuk istemci bileseni
          yonlendirmeyi yapiyor. */}
      <GuestOnly />
      <Navbar />
      <main className="flex-1">
        {/* Üst bant: hareketli "Waves" zemini (yalnızca burada) ve üstünde
            duran bir pencere. Metin shader'ın ÜSTÜNE doğrudan yazılmıyor --
            zemin koyu kahveden kreme gidiyor, metnin kontrastı yerden yere
            değişirdi. Pencere düz yüzey: okunaklık zemine bağlı değil. */}
        <section className="relative overflow-hidden border-b border-border bg-[#17120f]">
          {/* %80 opaklık: koyu temada kremli üst kısım sayfanın en parlak yeri
              oluyordu; shader değerlerine dokunmadan koyu zeminle yumuşatılıyor. */}
          <WavesBackground className="opacity-80" />
          <div className="relative mx-auto max-w-[1140px] px-5 py-14 md:py-[72px]">
            <div className="grid overflow-hidden rounded-lg border border-border bg-background shadow-lg md:grid-cols-[1fr_420px]">
              <div className="p-7 md:p-10">
                <p className="eyebrow">
                  <span className="rule-mark mr-2" />
                  İkinci el araç almadan önce
                </p>
                <h1 className="mt-5 text-[32px] font-extrabold leading-[1.11] tracking-[-0.9px] text-ink md:text-[40px]">
                  Almayı düşündüğün modelin bilinen arızalarını önceden gör.
                </h1>
                <p className="mt-5 max-w-lg text-base leading-relaxed text-foreground-muted">
                  Otorika, bir modelin kronik arıza kayıtlarını ve resmî muayene
                  istatistiklerini tek raporda toplar. Her kaydın kaynağı görünür;
                  bilmediğimiz yerde bilmediğimizi söyleriz.
                </p>
                <div className="mt-6">
                  <DatabaseStatsBadge />
                </div>
              </div>

              <div className="border-t border-border bg-surface p-7 md:border-l md:border-t-0">
                <h2 className="text-lg font-bold">Satın alma raporu</h2>
                <p className="mt-1 text-sm text-foreground-muted">
                  Hesap gerekmez. Motor kodunu da seçersen sonuçlar daralır.
                </p>
                <div className="mt-5">
                  <HomeLookup />
                </div>
              </div>
            </div>
          </div>
        </section>

        <section className="border-b border-border bg-surface">
          <div className="mx-auto max-w-6xl px-5 py-14">
            <h2 className="text-2xl font-bold tracking-[-0.5px]">Raporda ne var</h2>
            <ol className="mt-8 grid gap-8 md:grid-cols-3">
              {REPORT_CONTENTS.map((item, i) => (
                <li key={item.title} className="border-t-2 border-ink pt-4">
                  <span className="font-mono text-sm text-foreground-dim">0{i + 1}</span>
                  <h3 className="mt-2 font-bold">{item.title}</h3>
                  <p className="mt-2 text-sm leading-relaxed text-foreground-muted">{item.text}</p>
                </li>
              ))}
            </ol>
          </div>
        </section>

        <section className="border-b border-border">
          <div className="mx-auto grid max-w-6xl gap-10 px-5 py-14 md:grid-cols-[280px_1fr]">
            <div>
              <h2 className="text-2xl font-bold tracking-[-0.5px]">Duruşumuz</h2>
              <p className="mt-3 text-sm leading-relaxed text-foreground-muted">
                Bunlar tercih değil, kodda testle korunan kurallar.
              </p>
            </div>
            <dl className="grid gap-x-10 gap-y-8 sm:grid-cols-2">
              {PRINCIPLES.map((p) => (
                <div key={p.title}>
                  <dt className="font-bold">{p.title}</dt>
                  <dd className="mt-2 text-sm leading-relaxed text-foreground-muted">{p.text}</dd>
                </div>
              ))}
            </dl>
          </div>
        </section>

        <section className="border-b border-border bg-surface">
          <div className="mx-auto grid max-w-6xl gap-10 px-5 py-14 md:grid-cols-[280px_1fr]">
            <div>
              <h2 className="text-2xl font-bold tracking-[-0.5px]">Kapsam, açıkça</h2>
            </div>
            <div className="max-w-2xl space-y-4 text-[15px] leading-relaxed text-foreground-secondary">
              <p>
                Kronik arıza kayıtlarının büyük çoğunluğu ABD&apos;nin NHTSA şikâyet
                veritabanından geliyor. Renault, Fiat, Dacia, Peugeot gibi ABD&apos;de
                satılmayan markalarda kayıt az; Türkiye&apos;nin en çok sürdüğü
                araçların bir kısmı için rapor bugün ince.
              </p>
              <p>
                Bu boşluk, her biri en az iki bağımsız kaynakla elle girilen
                editoryal kayıtlarla kapanıyor. Proje açık kaynak; kayıt önerileri
                GitHub üzerinden incelenerek kabul ediliyor.
              </p>
              <a
                href={`${REPO_URL}/blob/main/CONTRIBUTING.md`}
                className="inline-flex items-center gap-1 font-medium text-brand underline-offset-2 hover:underline"
              >
                Nasıl katkı verilir
                <ArrowUpRight size={15} />
              </a>
            </div>
          </div>
        </section>

        <section className="mx-auto max-w-6xl px-5 py-14">
          <h2 className="text-2xl font-bold tracking-[-0.5px]">Diğer araçlar</h2>
          <div className="mt-6 grid gap-3 md:grid-cols-3">
            {TOOLS.map((tool) => (
              <Link key={tool.href} href={tool.href} className="card group block p-5">
                <span className="flex items-center justify-between font-semibold">
                  {tool.title}
                  <ArrowUpRight
                    size={16}
                    className="text-foreground-dim group-hover:text-foreground"
                  />
                </span>
                <span className="mt-2 block text-sm leading-relaxed text-foreground-muted">
                  {tool.text}
                </span>
              </Link>
            ))}
          </div>
        </section>

        <LatestNews />
      </main>
      <Footer />
    </>
  );
}
