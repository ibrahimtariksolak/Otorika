"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { NewsCard } from "@/components/news/NewsCard";
import { api } from "@/lib/api";
import type { NewsItem } from "@/types";

/**
 * Ana sayfadaki "son haberler" şeridi.
 *
 * Yayımlanmış haber YOKSA HİÇ GÖRÜNMEZ. Boş bir bölümü vitrine koymak,
 * kaldırılan eski geri çağırma özelliğinin hatasının aynısı olurdu: bölüm
 * var, içerik yok, kullanıcı "çalışmıyor" sanar. Haberler sayfası
 * doğrudan adresle erişilebilir; menüye içerik birikince eklenmeli.
 */
export function LatestNews() {
  const [items, setItems] = useState<NewsItem[]>([]);

  useEffect(() => {
    api.listNews({ limit: 3 }).then(setItems).catch(() => null);
  }, []);

  if (items.length === 0) return null;

  return (
    <section className="mx-auto max-w-6xl px-6 py-12">
      <div className="flex items-end justify-between gap-4">
        <h2 className="font-display text-2xl font-semibold tracking-tight">Son haberler</h2>
        <Link
          href="/news"
          className="inline-flex items-center gap-1 text-sm font-medium text-brand hover:text-brand-strong"
        >
          Tümü <ArrowRight size={14} />
        </Link>
      </div>
      <div className="mt-6 grid gap-4 md:grid-cols-3">
        {items.map((item) => (
          <NewsCard key={item.id} item={item} />
        ))}
      </div>
    </section>
  );
}
