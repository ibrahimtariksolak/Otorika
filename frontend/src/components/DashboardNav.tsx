"use client";

import Link from "next/link";
import {
  ClipboardList,
  Gauge,
  LogOut,
  MessageSquarePlus,
  ScanLine,
  ShieldCheck,
} from "lucide-react";
import { useAuth } from "@/lib/auth-context";
import { useRouter } from "next/navigation";

export function DashboardNav() {
  const { user, logout } = useAuth();
  const router = useRouter();

  return (
    <header className="border-b border-border bg-surface/80 backdrop-blur sticky top-0 z-40">
      <div className="mx-auto max-w-5xl px-6 h-16 flex items-center justify-between">
        <Link href="/dashboard" className="flex items-center gap-2 font-semibold text-lg">
          <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand text-white">
            <Gauge size={18} />
          </span>
          OtoIQ
        </Link>

        <div className="flex items-center gap-4">
          <Link
            href="/vehicle-report"
            className="inline-flex items-center gap-1.5 text-sm text-foreground-muted hover:text-foreground transition-colors"
          >
            <ClipboardList size={15} />
            <span className="hidden lg:inline">Satın alma raporu</span>
          </Link>
          <Link
            href="/dtc"
            className="inline-flex items-center gap-1.5 text-sm text-foreground-muted hover:text-foreground transition-colors"
          >
            <ScanLine size={15} />
            <span className="hidden lg:inline">Arıza kodu</span>
          </Link>
          <Link
            href="/report-issue"
            className="inline-flex items-center gap-1.5 text-sm text-foreground-muted hover:text-foreground transition-colors"
          >
            <MessageSquarePlus size={15} />
            <span className="hidden lg:inline">Arıza bildir</span>
          </Link>
          {/* Yönetici bağlantısı yalnızca admin rolüne gösterilir. Bu bir
              güvenlik önlemi değil, sadece kullanıcıya çalışmayacak bir
              bağlantı göstermemek için -- yetki backend'de zorlanıyor. */}
          {user?.role === "admin" && (
            <Link
              href="/admin"
              className="inline-flex items-center gap-1.5 rounded-lg bg-brand/10 px-2.5 py-1.5 text-sm font-medium text-brand transition-colors hover:bg-brand/15"
            >
              <ShieldCheck size={15} />
              <span className="hidden lg:inline">Yönetici</span>
            </Link>
          )}
          {user && (
            <span className="text-sm text-foreground-muted hidden sm:inline">
              {user.full_name}
            </span>
          )}
          <button
            onClick={() => {
              logout();
              router.push("/");
            }}
            className="inline-flex items-center gap-1.5 text-sm text-foreground-muted hover:text-foreground transition-colors"
          >
            <LogOut size={15} />
            Çıkış
          </button>
        </div>
      </div>
    </header>
  );
}
