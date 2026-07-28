import path from "path";
import type { NextConfig } from "next";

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
};

export default nextConfig;
