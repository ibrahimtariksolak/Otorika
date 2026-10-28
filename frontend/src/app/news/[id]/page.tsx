"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { ArrowLeft, ClipboardList } from "lucide-react";
import { PublicPageShell } from "@/components/PublicPageShell";
import { FadeIn } from "@/components/motion/FadeIn";
import { Chip } from "@/components/ui/Chip";
import {
  NEWS_KIND_LABEL,
  SourceLine,
  StalePriceNote,
  isStalePrice,
} from "@/components/news/NewsCard";
import { api } from "@/lib/api";
import type { NewsItem } from "@/types";

export default function NewsDetailPage() {
  const params = useParams<{ id: string }>();
  const [loaded, setLoaded] = useState<{ id: string; item: NewsItem | null } | null>(null);

  useEffect(() => {
    if (!params.id) return;
    const id = params.id;
    api
      .getNews(id)
      .then((item) => setLoaded({ id, item }))
      .catch(() => setLoaded({ id, item: null }));
  }, [params.id]);

  const item = loaded?.id === params.id ? loaded.item : undefined;

  return (
    <PublicPageShell>
      <div className="mx-auto max-w-2xl px-6 py-12">
        <Link
          href="/news"
          className="inline-flex items-center gap-1.5 text-sm text-foreground-muted transition-colors hover:text-foreground"
        >
          <ArrowLeft size={15} />
          Tüm haberler
        </Link>

        {item === undefined && (
          <div className="flex justify-center py-24">
            <div className="h-6 w-6 animate-spin rounded-full border-2 border-border border-t-brand" />
          </div>
        )}
        {item === null && <p className="mt-10 text-foreground-muted">Haber bulunamadı.</p>}

        {item && (
          <FadeIn className="mt-6">
            <div className="flex flex-wrap items-center gap-2">
              <Chip label={NEWS_KIND_LABEL[item.kind]} />
              {(item.brand || item.model) && (
                <span className="text-sm text-foreground-muted">
                  {[item.brand, item.model].filter(Boolean).join(" ")}
                </span>
              )}
            </div>
            <h1 className="font-display mt-4 text-2xl font-semibold leading-snug tracking-tight">
              {item.title}
            </h1>
            <div className="mt-3 flex flex-col gap-1.5">
              <SourceLine item={item} />
              {isStalePrice(item) && <StalePriceNote />}
            </div>

            <p className="mt-6 text-base leading-relaxed">{item.summary}</p>
            {item.body && (
              <div className="mt-4 whitespace-pre-line text-sm leading-relaxed text-foreground-muted">
                {item.body}
              </div>
            )}

            {item.brand && item.model && (
              <Link
                href={`/vehicle-report?${new URLSearchParams({ brand: item.brand, model: item.model })}`}
                className="card mt-8 flex items-center gap-3 p-5 transition-colors hover:border-brand/40"
              >
                <ClipboardList size={18} className="text-brand" />
                <span className="text-sm">
                  {item.brand} {item.model} için bilinen kronik arızaları ve muayene
                  istatistiklerini gör
                </span>
              </Link>
            )}
          </FadeIn>
        )}
      </div>
    </PublicPageShell>
  );
}
