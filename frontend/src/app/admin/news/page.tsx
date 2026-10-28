"use client";

import { useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { Eye, EyeOff, Pencil, Plus, Trash2 } from "lucide-react";
import { Input } from "@/components/ui/Input";
import { Textarea } from "@/components/ui/Textarea";
import { Button } from "@/components/ui/Button";
import { Chip } from "@/components/ui/Chip";
import { FadeIn } from "@/components/motion/FadeIn";
import { NEWS_KIND_LABEL, formatSourceDate } from "@/components/news/NewsCard";
import { api, ApiError } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import type { NewsItemAdmin, NewsItemWrite, NewsKind } from "@/types";

const EMPTY: NewsItemWrite = {
  kind: "recall",
  title: "",
  summary: "",
  body: "",
  brand: "",
  model: "",
  source_name: "",
  source_url: "",
  source_date: "",
};

function toForm(item: NewsItemAdmin): NewsItemWrite {
  return {
    kind: item.kind,
    title: item.title,
    summary: item.summary,
    body: item.body ?? "",
    brand: item.brand ?? "",
    model: item.model ?? "",
    source_name: item.source_name,
    source_url: item.source_url ?? "",
    source_date: item.source_date,
  };
}

/**
 * Haber editörü: taslak -> yayın.
 *
 * Yayındaki haber düzenlenemez (backend 409 döner): önce yayından
 * kaldırılır. Aksi hâlde onaylanmış metin sessizce değişir ve yayın
 * kaydı artık başka bir metni gösterir.
 *
 * Metin kendi cümlelerimizle yazılır. Üreticinin basın metnini ya da bir
 * haber sitesinin yazısını kopyalamak -- ya da bir yapay zekâya yeniden
 * yazdırmak -- telif ihlalidir; olgular serbest, anlatım değil.
 */
export default function AdminNewsPage() {
  const { token } = useAuth();
  const [items, setItems] = useState<NewsItemAdmin[] | null>(null);
  const [editing, setEditing] = useState<{ id: string | null; form: NewsItemWrite } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  function refresh() {
    if (!token) return;
    api.adminListNews(token).then(setItems).catch(() => setError("Haberler yüklenemedi."));
  }

  useEffect(() => {
    if (!token) return;
    api.adminListNews(token).then(setItems).catch(() => setError("Haberler yüklenemedi."));
  }, [token]);

  async function save(e: FormEvent) {
    e.preventDefault();
    if (!token || !editing) return;
    setSaving(true);
    setError(null);
    try {
      if (editing.id) await api.adminUpdateNews(editing.id, editing.form, token);
      else await api.adminCreateNews(editing.form, token);
      setEditing(null);
      refresh();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Kaydedilemedi.");
    } finally {
      setSaving(false);
    }
  }

  async function act(fn: () => Promise<unknown>) {
    setError(null);
    try {
      await fn();
      refresh();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "İşlem başarısız.");
    }
  }

  const set = <K extends keyof NewsItemWrite>(key: K, value: NewsItemWrite[K]) =>
    setEditing((prev) => (prev ? { ...prev, form: { ...prev.form, [key]: value } } : prev));

  return (
    <main className="flex-1">
      <div className="mx-auto max-w-5xl px-6 py-10">
        <FadeIn className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <h1 className="font-display text-2xl font-semibold tracking-tight">Haberler</h1>
            <p className="mt-1.5 max-w-2xl text-sm leading-relaxed text-foreground-muted">
              Geri çağırma, lansman ve fiyat haberleri. Kaynak adı ve kaynağın tarihi
              zorunlu. Metni kendi cümlelerinle yaz — kaynak metni kopyalama.
            </p>
          </div>
          {!editing && (
            <Button onClick={() => setEditing({ id: null, form: { ...EMPTY } })}>
              <Plus size={16} />
              Yeni haber
            </Button>
          )}
        </FadeIn>

        {error && <p className="mt-4 text-sm text-danger">{error}</p>}

        {editing && (
          <form onSubmit={save} className="card mt-6 flex flex-col gap-4 p-6">
            <div className="flex flex-col gap-1.5">
              <label htmlFor="kind" className="text-sm font-medium">Tür</label>
              <select
                id="kind"
                value={editing.form.kind}
                onChange={(e) => set("kind", e.target.value as NewsKind)}
                className="rounded-lg border border-border bg-surface-sunken px-3.5 py-2.5 text-sm"
              >
                {(Object.keys(NEWS_KIND_LABEL) as NewsKind[]).map((k) => (
                  <option key={k} value={k}>{NEWS_KIND_LABEL[k]}</option>
                ))}
              </select>
            </div>
            <Input label="Başlık" name="title" required minLength={5} maxLength={160}
              value={editing.form.title} onChange={(e) => set("title", e.target.value)} />
            <Textarea label="Özet" name="summary" required minLength={20} maxLength={600} showCount rows={3}
              value={editing.form.summary} onChange={(e) => set("summary", e.target.value)} />
            <Textarea label="Ayrıntı (opsiyonel)" name="body" maxLength={10000} rows={6}
              value={editing.form.body ?? ""} onChange={(e) => set("body", e.target.value)} />
            <div className="grid gap-4 sm:grid-cols-2">
              <Input label="Marka (opsiyonel)" name="brand" maxLength={100}
                value={editing.form.brand ?? ""} onChange={(e) => set("brand", e.target.value)} />
              <Input label="Model (opsiyonel)" name="model" maxLength={100}
                value={editing.form.model ?? ""} onChange={(e) => set("model", e.target.value)} />
            </div>
            <div className="grid gap-4 sm:grid-cols-[1fr_auto]">
              <Input label="Kaynak adı" name="source_name" required minLength={2} maxLength={200}
                placeholder="ör. Üreticinin Türkiye basın duyurusu"
                value={editing.form.source_name} onChange={(e) => set("source_name", e.target.value)} />
              <Input label="Kaynak tarihi" name="source_date" type="date" required
                max={new Date().toISOString().slice(0, 10)}
                value={editing.form.source_date} onChange={(e) => set("source_date", e.target.value)} />
            </div>
            <Input label="Kaynak bağlantısı (opsiyonel)" name="source_url" type="url" maxLength={500}
              placeholder="https://"
              value={editing.form.source_url ?? ""} onChange={(e) => set("source_url", e.target.value)} />
            <div className="flex gap-3">
              <Button type="submit" loading={saving}>{editing.id ? "Kaydet" : "Taslak oluştur"}</Button>
              <Button type="button" variant="ghost" onClick={() => setEditing(null)}>Vazgeç</Button>
            </div>
          </form>
        )}

        <div className="mt-8 flex flex-col gap-3">
          {items?.length === 0 && (
            <p className="card p-6 text-sm text-foreground-muted">Henüz haber yok.</p>
          )}
          {items?.map((item) => (
            <div key={item.id} className="card flex flex-wrap items-start justify-between gap-4 p-5">
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-2">
                  <Chip label={item.status === "published" ? "Yayında" : "Taslak"}
                    tone={item.status === "published" ? "brand" : "neutral"} />
                  <span className="text-xs text-foreground-muted">{NEWS_KIND_LABEL[item.kind]}</span>
                </div>
                <p className="mt-2 font-medium">{item.title}</p>
                <p className="mt-1 text-xs text-foreground-dim">
                  Kaynak: {item.source_name} · {formatSourceDate(item.source_date)}
                </p>
              </div>
              <div className="flex shrink-0 items-center gap-2">
                {item.status === "published" ? (
                  <>
                    <Link href={`/news/${item.id}`} className="text-sm text-brand hover:underline">Görüntüle</Link>
                    <Button variant="secondary" onClick={() => token && act(() => api.adminUnpublishNews(item.id, token))}>
                      <EyeOff size={14} /> Yayından kaldır
                    </Button>
                  </>
                ) : (
                  <>
                    <Button variant="ghost" onClick={() => setEditing({ id: item.id, form: toForm(item) })}>
                      <Pencil size={14} /> Düzenle
                    </Button>
                    <Button variant="ghost" onClick={() => token && act(() => api.adminDeleteNews(item.id, token))}>
                      <Trash2 size={14} /> Sil
                    </Button>
                    <Button onClick={() => token && act(() => api.adminPublishNews(item.id, token))}>
                      <Eye size={14} /> Yayınla
                    </Button>
                  </>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>
    </main>
  );
}
