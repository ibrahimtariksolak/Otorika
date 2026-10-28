/**
 * Giriş/kayıt sonrası dönülecek adres (`?next=`).
 *
 * Yalnızca SİTE İÇİ yol kabul edilir. `next` parametresini doğrulamadan
 * kullanmak klasik bir açık yönlendirme (open redirect) açığıdır:
 * `/login?next=https://sahte-site.com` bağlantısı, kullanıcıyı gerçek
 * giriş sayfamızdan geçirip saldırganın sayfasına bırakır. `//evil.com`
 * ve `/\evil.com` da tarayıcıda başka bir alan adına gider -- "/" ile
 * başlaması yetmez.
 */
export function safeNextPath(raw: string | null | undefined, fallback = "/dashboard"): string {
  if (!raw) return fallback;
  if (!raw.startsWith("/") || raw.startsWith("//") || raw.startsWith("/\\")) {
    return fallback;
  }
  return raw;
}

/** Mevcut adresteki `?next=` -- yalnızca tarayıcıda, olay işleyicilerinden çağrılır. */
export function nextFromLocation(fallback = "/dashboard"): string {
  if (typeof window === "undefined") return fallback;
  return safeNextPath(new URLSearchParams(window.location.search).get("next"), fallback);
}

export function withNext(path: "/login" | "/register", next: string): string {
  return `${path}?next=${encodeURIComponent(next)}`;
}
