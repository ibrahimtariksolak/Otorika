"use client";

import { useEffect, useState } from "react";
import { Newspaper } from "lucide-react";
import { PublicPageShell } from "@/components/PublicPageShell";
import { FadeIn, Stagger, StaggerItem } from "@/components/motion/FadeIn";
import { NEWS_KIND_LABEL, NewsCard } from "@/components/news/NewsCard";
import { api } from "@/lib/api";
import type { NewsItem, NewsKind } from "@/types";

const FILTERS: (NewsKind | null)[] = [null, "recall", "launch", "price"];

/**
 * Araç haberleri -- salt okunur, editoryal.
 *
 * Yorum ya da beğeni YOK: o kapı forumun geri gelmesi demek (bkz.
 * CLAUDE.md "Reddedilen fikirler"). Her haberde kaynak ve kaynağın
 * tarihi görünür.
 */
export default function NewsPage() {
  const [kind, setKind] = useState<NewsKind | null>(null);
  const [loaded, setLoaded] = useState<{ kind: NewsKind | null; items: NewsItem[] | null } | null>(
    null
  );

  useEffect(() => {
    let cancelled = false;
    api
      .listNews({ kind: kind ?? undefined, limit: 50 })
      .then((items) => !cancelled && setLoaded({ kind, items }))
      .catch(() => !cancelled && setLoaded({ kind, items: null }));
    return () => {
      cancelled = true;
    };
  }, [kind]);

  const ready = loaded && loaded.kind === kind;

  return (
    <PublicPageShell>
      <div className="mx-auto max-w-3xl px-6 py-12">
        <FadeIn>
          <span className="inline-flex items-center gap-1.5 text-xs font-medium text-brand bg-brand/10 border border-brand/20 px-3 py-1 rounded-full">
            <Newspaper size={13} />
            Editoryal — her haberin kaynağı ve tarihi görünür
          </span>
          <h1 className="font-display mt-5 text-3xl font-semibold tracking-tight">Araç haberleri</h1>
          <p className="mt-3 text-foreground-muted leading-relaxed">
            Geri çağırma duyuruları, yeni modeller ve fiyat/kampanya haberleri. Her
            haber yayından önce bir editör tarafından kontrol edilir.
          </p>
        </FadeIn>

        <div className="mt-8 flex flex-wrap gap-2">
          {FILTERS.map((f) => (
            <button
              key={f ?? "all"}
              type="button"
              onClick={() => setKind(f)}
              className={`rounded-full px-3.5 py-1.5 text-sm transition-colors ${
                kind === f
                  ? "bg-brand/10 font-medium text-brand"
                  : "text-foreground-muted hover:text-foreground"
              }`}
            >
              {f ? NEWS_KIND_LABEL[f] : "Tümü"}
            </button>
          ))}
        </div>

        <div className="mt-6">
          {!ready && (
            <div className="flex justify-center py-16">
              <div className="h-6 w-6 animate-spin rounded-full border-2 border-border border-t-brand" />
            </div>
          )}
          {ready && loaded.items === null && (
            <p className="text-sm text-danger">Haberler yüklenemedi.</p>
          )}
          {ready && loaded.items?.length === 0 && (
            <p className="card p-6 text-sm text-foreground-muted">
              Bu başlıkta henüz yayımlanmış haber yok.
            </p>
          )}
          {ready && loaded.items && loaded.items.length > 0 && (
            <Stagger className="flex flex-col gap-4">
              {loaded.items.map((item) => (
                <StaggerItem key={item.id}>
                  <NewsCard item={item} />
                </StaggerItem>
              ))}
            </Stagger>
          )}
        </div>
      </div>
    </PublicPageShell>
  );
}
