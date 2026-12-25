import type { Metadata } from "next";
import { IBM_Plex_Mono, Nunito } from "next/font/google";
import "./globals.css";
import { AuthProvider } from "@/lib/auth-context";

/*
  Tipografi: Nunito gövde ve başlık, IBM Plex Mono arıza kodu ve sayı.
  Palet PostHog'dan (bkz. globals.css); onun fontu RoundHog lisanslı ve
  açık kaynak depoda dağıtılamaz, Nunito yuvarlak hatlı OFL karşılığı.
  latin-ext: Türkçe ş/ğ/ı/İ. next/font: derleme sırasında indirilir,
  çalışma zamanında Google'a istek gitmez.
*/
const nunito = Nunito({
  subsets: ["latin", "latin-ext"],
  weight: ["500", "600", "700", "800"],
  variable: "--font-nunito",
  display: "swap",
});

const plexMono = IBM_Plex_Mono({
  subsets: ["latin", "latin-ext"],
  weight: ["400", "500", "600"],
  variable: "--font-plex-mono",
  display: "swap",
});

export const metadata: Metadata = {
  title: "Otorika — İkinci el araç almadan önce",
  description:
    "İkinci el araç almadan önce o modelin bilinen kronik arızalarını, resmî muayene istatistiklerini ve arıza kodlarının anlamını gör. Açık kaynak.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="tr"
      className={`h-full antialiased ${nunito.variable} ${plexMono.variable}`}
      // Tek koyu tema: tarayıcının form kontrolleri ve kaydırma çubuğu da
      // koyu çizilsin.
      style={{ colorScheme: "dark" }}
    >
      <body className="min-h-full flex flex-col bg-background text-foreground">
        <AuthProvider>{children}</AuthProvider>
      </body>
    </html>
  );
}
