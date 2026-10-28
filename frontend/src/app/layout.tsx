import type { Metadata } from "next";
import { Manrope, Space_Grotesk } from "next/font/google";
import "./globals.css";
import { AuthProvider } from "@/lib/auth-context";

/*
  Tasarım dilinin tipografisi. next/font ile yükleniyor: fontlar derleme
  sırasında indirilip kendi alanımızdan sunulur, çalışma zamanında Google'a
  istek gitmez ve düzen kayması (layout shift) olmaz.
*/
const manrope = Manrope({
  subsets: ["latin", "latin-ext"], // latin-ext: Türkçe ş/ğ/ı/İ karakterleri
  variable: "--font-manrope",
  display: "swap",
});

const spaceGrotesk = Space_Grotesk({
  subsets: ["latin", "latin-ext"],
  variable: "--font-space-grotesk",
  display: "swap",
});

export const metadata: Metadata = {
  title: "Otorika — Araç sağlığı ve kronik arıza platformu",
  description:
    "İkinci el alırken aracın bilinen kronik arızalarını, arıza kodlarının anlamını ve bakım geçmişini tek yerde gör.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="tr"
      // Uygulama tek koyu tema üzerine tasarlandı; tarayıcının form
      // kontrolleri ve kaydırma çubuğu da koyu render edilsin diye
      // color-scheme'i açıkça bildiriyoruz.
      className={`h-full antialiased ${manrope.variable} ${spaceGrotesk.variable}`}
      style={{ colorScheme: "dark" }}
    >
      <body className="min-h-full flex flex-col bg-background text-foreground">
        <AuthProvider>{children}</AuthProvider>
      </body>
    </html>
  );
}
