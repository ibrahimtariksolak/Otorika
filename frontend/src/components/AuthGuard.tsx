"use client";

import { useEffect, type ReactNode } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth-context";
import { withNext } from "@/lib/next-path";

export function AuthGuard({ children }: { children: ReactNode }) {
  const { token, loading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!loading && !token) {
      // Girişten sonra kullanıcı gitmek istediği sayfaya dönsün; eskiden
      // her korumalı bağlantı sessizce panele çıkıyordu.
      const here = window.location.pathname + window.location.search;
      router.replace(withNext("/login", here));
    }
  }, [loading, token, router]);

  if (loading || !token) {
    return (
      <div className="flex-1 flex items-center justify-center py-24">
        <div className="h-6 w-6 rounded-full border-2 border-border border-t-brand animate-spin" />
      </div>
    );
  }

  return <>{children}</>;
}
