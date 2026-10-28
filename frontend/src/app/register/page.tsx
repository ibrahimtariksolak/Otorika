"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { Gauge } from "lucide-react";
import { GuestOnly } from "@/components/AuthRedirect";
import { useAuth } from "@/lib/auth-context";
import { ApiError } from "@/lib/api";
import { nextFromLocation, withNext } from "@/lib/next-path";
import { Input } from "@/components/ui/Input";
import { Button } from "@/components/ui/Button";
import { FadeIn } from "@/components/motion/FadeIn";

export default function RegisterPage() {
  const router = useRouter();
  const { register } = useAuth();
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);

    if (password.length < 8) {
      setError("Parola en az 8 karakter olmalı.");
      return;
    }

    setLoading(true);
    try {
      await register(email, fullName, password);
      router.push(nextFromLocation());
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Bir şeyler ters gitti.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="flex-1 flex items-center justify-center px-6 py-16">
      {/* Zaten hesabi olan biri kayit formunu gormemeli. */}
      <GuestOnly />
      <FadeIn className="w-full max-w-sm">
        <Link href="/" className="flex items-center gap-2 font-display font-semibold text-lg justify-center">
          <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-brand-strong to-brand-deep text-on-brand shadow-glow">
            <Gauge size={18} />
          </span>
          Otorika
        </Link>

        <h1 className="font-display mt-8 text-2xl font-semibold tracking-tight text-center">
          Hesap oluştur
        </h1>
        <p className="mt-2 text-sm text-foreground-muted text-center">
          Ücretsiz — aracını ekle, teşhis almaya başla.
        </p>

        <form onSubmit={onSubmit} className="card mt-8 flex flex-col gap-4 p-6">
          <Input
            label="Ad soyad"
            type="text"
            name="full_name"
            autoComplete="name"
            required
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
          />
          <Input
            label="E-posta"
            type="email"
            name="email"
            autoComplete="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
          <Input
            label="Parola"
            type="password"
            name="password"
            autoComplete="new-password"
            required
            minLength={8}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
          {error && <p className="text-sm text-danger">{error}</p>}
          <Button type="submit" loading={loading} className="w-full mt-2">
            Hesap oluştur
          </Button>
        </form>

        <p className="mt-6 text-sm text-foreground-muted text-center">
          Zaten hesabın var mı?{" "}
          {/* `?next=` taşınır: davetten gelip zaten hesabı olan kullanıcı
              girişten sonra da gitmek istediği yere dönmeli. Adres
              render'da değil tıklamada okunur (sunucu render'ı ile
              uyuşmazlık olmasın diye). */}
          <Link
            href="/login"
            onClick={(e) => {
              e.preventDefault();
              router.push(withNext("/login", nextFromLocation()));
            }}
            className="text-brand font-medium hover:underline"
          >
            Giriş yap
          </Link>
        </p>
      </FadeIn>
    </main>
  );
}
