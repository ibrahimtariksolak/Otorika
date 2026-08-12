import path from "path";
import type { NextConfig } from "next";

const isDev = process.env.NODE_ENV === "development";

/**
 * API adresi CSP'nin connect-src listesine eklenmeli, yoksa tarayıcı
 * backend'e giden istekleri engeller. Ortam değişkeni yoksa yerel
 * geliştirme adresi varsayılır.
 */
const apiOrigin = (() => {
  const raw = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";
  try {
    return new URL(raw).origin;
  } catch {
    return "http://localhost:8000";
  }
})();

/**
 * Content-Security-Policy.
 *
 * 'unsafe-inline' (style-src) Tailwind ve Next.js'in ürettiği satır içi
 * stiller için zorunlu; kaldırılırsa sayfa stilsiz görünür.
 *
 * 'unsafe-inline' (script-src) BİLİNÇLİ bir kalıcı ödünleşim, unutulmuş
 * bir ayar değil: Next.js App Router kendi hydration/bootstrap
 * script'lerini satır içi çalıştırır, bunu kaldırmak nonce-tabanlı CSP'ye
 * geçiş gerektirir (middleware.ts eklemek, her istekte nonce üretip hem
 * response header'ına hem Next'in script etiketlerine iletmek -- bkz.
 * Next.js resmi "Strict CSP" dokümantasyonu). Bugün frontend'de HİÇBİR
 * XSS enjeksiyon vektörü yok (dangerouslySetInnerHTML/innerHTML kullanımı
 * sıfır, denetlendi) -- yani bu satırın savunacağı somut bir açık şu an
 * yok. Gerçek bir enjeksiyon vektörü ortaya çıkarsa veya üçüncü taraf
 * script eklenirse, nonce geçişi yeniden değerlendirilmeli.
 *
 * 'unsafe-eval' YALNIZCA geliştirmede var -- Next.js'in hızlı yenileme
 * (fast refresh) mekanizması bunu gerektiriyor. Üretimde kapalı olması,
 * XSS savunmasının asıl değerli kısmı.
 */
const csp = [
  "default-src 'self'",
  `script-src 'self' 'unsafe-inline'${isDev ? " 'unsafe-eval'" : ""}`,
  "style-src 'self' 'unsafe-inline'",
  "img-src 'self' data: blob:",
  // next/font fontları kendi alanımızdan sunar; dışarıya font isteği gitmez.
  "font-src 'self'",
  `connect-src 'self' ${apiOrigin}${isDev ? " ws: wss:" : ""}`,
  // Clickjacking savunması: X-Frame-Options'ın modern karşılığı.
  "frame-ancestors 'none'",
  "object-src 'none'",
  "base-uri 'self'",
  "form-action 'self'",
  "upgrade-insecure-requests",
].join("; ");

const securityHeaders = [
  { key: "Content-Security-Policy", value: csp },
  // frame-ancestors'ı desteklemeyen eski tarayıcılar için yedek.
  { key: "X-Frame-Options", value: "DENY" },
  // Tarayıcının içerik tipini tahmin etmesini engeller (MIME sniffing).
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
  // Uygulamanın ihtiyacı olmayan cihaz yetkilerini kapatır.
  {
    key: "Permissions-Policy",
    value: "camera=(), microphone=(), geolocation=(), interest-cohort=()",
  },
  // HSTS yalnızca üretimde: geliştirmede http://localhost'u kalıcı olarak
  // https'e zorlar ve tarayıcı önbelleğinde uzun süre kalıcı hasar bırakır.
  ...(isDev
    ? []
    : [
        {
          key: "Strict-Transport-Security",
          value: "max-age=63072000; includeSubDomains; preload",
        },
      ]),
];

const nextConfig: NextConfig = {
  turbopack: {
    // Workspace kokunu acikca bu klasore sabitler.
    //
    // Aksi halde Next.js, ust dizinlerde baska bir lockfile gorurse (ör. repo
    // kokunde kazara olusmus bir package-lock.json) workspace kokunu yanlis
    // secip modul cozumlemeyi bozabiliyor -- "Cannot find module 'lucide-react'"
    // hatasinin kaynagi buydu. Ayrica her baslangicta cikan
    // "inferred your workspace root" uyarisini da susturur.
    root: path.resolve(process.cwd()),
  },

  // Ikon paketlerinden yalnizca kullanilan sembolleri paketle. lucide-react
  // 1000'den fazla ikon icerir; bu ayar olmadan gelistirme derlemesi tum
  // modulu isler ve ilk sayfa derlemesi belirgin sekilde yavaslar.
  experimental: {
    optimizePackageImports: ["lucide-react"],
  },

  reactStrictMode: true,

  // Sunucu sürümünü sızdıran X-Powered-By başlığını kaldır.
  poweredByHeader: false,

  async headers() {
    return [{ source: "/:path*", headers: securityHeaders }];
  },
};

export default nextConfig;
