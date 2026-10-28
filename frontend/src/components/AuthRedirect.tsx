"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { useAuth } from "@/lib/auth-context";
import { nextFromLocation, withNext } from "@/lib/next-path";

/**
 * Oturum durumuna göre yönlendirme yapan iki küçük bileşen.
 *
 * NEDEN AYRI BİR DOSYA
 *
 * Bu kontrol hiçbir yerde yoktu ve bu somut hataya yol açtı: giriş yapmış
 * kullanıcı ana sayfaya dönebiliyor ve orada "Ücretsiz hesap oluştur"
 * yazan bir kart görüyordu. Yani ürün, zaten sahip olduğu şeyi ona
 * satmaya çalışıyordu.
 *
 * Aynı boşluğun sessiz olan tarafı da vardı: /dashboard yetkisiz
 * girildiğinde /login'e göndermiyor, `token` null olduğu için araç
 * listesini hiç istemiyor ve kullanıcıya SONSUZA KADAR DÖNEN bir yükleme
 * çemberi gösteriyordu. Hata mesajı yok, yönlendirme yok -- yalnızca
 * bekleme.
 *
 * İkisi de "oturum durumu sayfaya kim bakabilir sorusunu belirlemeli"
 * kuralının eksikliğinden doğuyor. Tek yerde tanımlamak, üçüncü bir
 * sayfada tekrar unutulmasını engeller.
 */

/**
 * Yalnızca oturum AÇMAMIŞ kullanıcılara açık sayfalar için.
 * (Ana sayfa, giriş, kayıt.)
 *
 * `token`'a bakar, `isAuthenticated`'e DEĞİL. Fark önemli:
 * `isAuthenticated` ayrıca /auth/me yanıtını bekler, yani ağ turu kadar
 * gecikir ve kullanıcı o sürede tanıtım sayfasını görür. `token`
 * localStorage'dan ilk render'da okunur. Token geçersizse zaten
 * auth-context onu temizler ve aşağıdaki RequireAuth kullanıcıyı
 * /login'e alır -- yani erken yönlendirmenin bedeli yok.
 */
export function GuestOnly() {
  const { token } = useAuth();
  const router = useRouter();

  useEffect(() => {
    // `replace`, `push` DEĞİL: geri tuşu kullanıcıyı yönlendirilen
    // sayfaya geri fırlatıp sonsuz döngü hissi yaratmamalı.
    // `?next=` varsa oraya: kayıt olduktan hemen sonra GuestOnly devreye
    // girip kullanıcıyı gitmek istediği yerden (ör. ön-doldurulmuş araç
    // ekleme formu) koparıp panele atmamalı.
    if (token) router.replace(nextFromLocation());
  }, [token, router]);

  return null;
}

/**
 * Oturum GEREKTİREN sayfalar için.
 *
 * `loading` bitene kadar bekler; yoksa sayfa açılır açılmaz, token
 * localStorage'dan okunmadan önce herkesi /login'e atardı.
 */
export function RequireAuth() {
  const { token, loading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!loading && !token) {
      router.replace(withNext("/login", window.location.pathname + window.location.search));
    }
  }, [loading, token, router]);

  return null;
}
