"use client";

import Link from "next/link";
import { Gauge, LogOut, MessageSquarePlus } from "lucide-react";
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
            href="/report-issue"
            className="inline-flex items-center gap-1.5 text-sm text-foreground-muted hover:text-foreground transition-colors"
          >
            <MessageSquarePlus size={15} />
            <span className="hidden sm:inline">Arıza bildir</span>
          </Link>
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
