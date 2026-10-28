import Link from "next/link";
import { AlertTriangle, CalendarClock, ExternalLink } from "lucide-react";
import { Chip } from "@/components/ui/Chip";
import { HoverLift } from "@/components/motion/HoverLift";
import type { NewsItem, NewsKind } from "@/types";

export const NEWS_KIND_LABEL: Record<NewsKind, string> = {
  recall: "Geri çağırma",
  launch: "Lansman",
  price: "Fiyat / kampanya",
};

const KIND_TONE: Record<NewsKind, "danger" | "brand" | "accent"> = {
  recall: "danger",
  launch: "brand",
  price: "accent",
};

/** Fiyat haberi bu kadar günden eskiyse rakamlar güncel olmayabilir. */
export const PRICE_STALE_DAYS = 90;

export function formatSourceDate(iso: string): string {
  return new Date(`${iso}T00:00:00`).toLocaleDateString("tr-TR");
}

export function isStalePrice(item: Pick<NewsItem, "kind" | "source_date">): boolean {
  if (item.kind !== "price") return false;
  const ageDays = (Date.now() - new Date(`${item.source_date}T00:00:00`).getTime()) / 86_400_000;
  return ageDays > PRICE_STALE_DAYS;
}

/**
 * Kaynak satırı -- HER haberde görünür, isteğe bağlı değil.
 *
 * Fiyat ve kampanya rakamları eskir; kaynağın tarihi okuyucunun önünde
 * durmazsa iki yıllık bir fiyat bugünkü gibi okunur.
 */
export function SourceLine({ item, withLink = true }: { item: NewsItem; withLink?: boolean }) {
  return (
    <p className="flex flex-wrap items-center gap-x-1.5 gap-y-1 text-xs text-foreground-dim">
      <CalendarClock size={12} />
      Kaynak: {item.source_name} · {formatSourceDate(item.source_date)}
      {withLink && item.source_url && (
        <a
          href={item.source_url}
          target="_blank"
          rel="noopener noreferrer nofollow"
          className="inline-flex items-center gap-0.5 text-brand hover:underline"
        >
          bağlantı <ExternalLink size={11} />
        </a>
      )}
    </p>
  );
}

export function StalePriceNote() {
  return (
    <p className="flex items-start gap-1.5 text-xs text-accent">
      <AlertTriangle size={12} className="mt-0.5 shrink-0" />
      Bu fiyat bilgisi {PRICE_STALE_DAYS} günden eski; güncel fiyatı satıcıdan teyit edin.
    </p>
  );
}

export function NewsCard({ item }: { item: NewsItem }) {
  const vehicle = [item.brand, item.model].filter(Boolean).join(" ");
  return (
    <Link href={`/news/${item.id}`} className="block">
      <HoverLift className="card p-5">
        <div className="flex flex-wrap items-center gap-2">
          <Chip label={NEWS_KIND_LABEL[item.kind]} tone={KIND_TONE[item.kind]} />
          {vehicle && <span className="text-xs text-foreground-muted">{vehicle}</span>}
        </div>
        <h3 className="mt-3 font-display font-semibold leading-snug">{item.title}</h3>
        <p className="mt-1.5 text-sm leading-relaxed text-foreground-muted line-clamp-3">
          {item.summary}
        </p>
        <div className="mt-3 flex flex-col gap-1.5">
          {/* Kart zaten bir bağlantı; içine ikinci bir <a> koymak geçersiz
              HTML (iç içe bağlantı). Kaynak bağlantısı detay sayfasında. */}
          <SourceLine item={item} withLink={false} />
          {isStalePrice(item) && <StalePriceNote />}
        </div>
      </HoverLift>
    </Link>
  );
}
