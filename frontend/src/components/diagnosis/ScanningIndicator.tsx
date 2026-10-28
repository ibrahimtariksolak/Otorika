"use client";

import { useEffect, useState } from "react";
import { Sparkles } from "lucide-react";

const LOADING_STEPS = [
  "Belirtiler analiz ediliyor...",
  "Kronik arıza veritabanı taranıyor...",
  "Benzer kayıtlar karşılaştırılıyor...",
  "Olası nedenler değerlendiriliyor...",
  "Teşhis hazırlanıyor...",
];

/** Teşhis beklenirken gösterilen adımlı gösterge (kayıtlı ve hızlı teşhis ortak). */
export function ScanningIndicator() {
  const [stepIndex, setStepIndex] = useState(0);

  useEffect(() => {
    const interval = setInterval(() => {
      setStepIndex((i) => Math.min(i + 1, LOADING_STEPS.length - 1));
    }, 2600);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="flex flex-col items-center gap-5 py-6">
      <div className="relative flex h-16 w-16 items-center justify-center">
        <span className="absolute inset-0 rounded-full bg-brand/20 animate-ping" />
        <span className="absolute inset-2 rounded-full bg-brand/10" />
        <Sparkles size={26} className="relative text-brand" />
      </div>
      <p className="text-sm text-foreground-muted transition-opacity duration-300" key={stepIndex}>
        {LOADING_STEPS[stepIndex]}
      </p>
    </div>
  );
}
