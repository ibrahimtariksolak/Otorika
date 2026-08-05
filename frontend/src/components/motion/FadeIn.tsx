"use client";

import { motion } from "framer-motion";
import type { ReactNode } from "react";

/**
 * VARSAYILAN: HEMEN OYNAT. Kaydırmaya bağlı animasyon opsiyoneldir.
 *
 * Bu tercih bir hatadan sonra yapıldı. Bileşenler eskiden `whileInView`
 * ile çalışıyordu: öğeler `opacity: 0` ile mount olup, IntersectionObserver
 * onları görünür alanda saydığında açılıyordu. Bu, sayfa ilk açıldığında
 * yerinde duran tanıtım bölümleri için doğru davranış.
 *
 * Ama bu uygulamadaki içeriğin neredeyse tamamı ASENKRON geliyor: arama
 * sonuçları, raporlar, araç listeleri hep bir istekten sonra beliriyor.
 * O anda observer güvenilir tetiklenmiyor ve içerik EKRANDA AMA GÖRÜNMEZ
 * kalıyor. Nitekim kronik arıza aramasında "2 kayıt bulundu" yazıp
 * kartların hiç çıkmaması tam olarak buydu.
 *
 * Görünmezlik, animasyonun kazandırdığı her şeyden pahalı bir hata. Bu
 * yüzden varsayılan güvenli tarafta: içerik her hâlükârda görünür.
 * Kaydırmaya bağlı efekt isteyen (açılış sayfası) `onScroll` verir.
 */
type MotionBase = {
  children: ReactNode;
  className?: string;
  /**
   * Kaydırma ile tetiklensin. YALNIZCA sayfa açılışında zaten yerinde
   * duran içerik için kullanın -- asenkron gelen veride görünmezliğe
   * yol açar.
   */
  onScroll?: boolean;
};

const SCROLL_VIEWPORT = { once: true, margin: "-80px" } as const;
const EASE = [0.16, 1, 0.3, 1] as const;

export function FadeIn({
  children,
  delay = 0,
  y = 16,
  className,
  onScroll = false,
}: MotionBase & { delay?: number; y?: number }) {
  const visible = { opacity: 1, y: 0 };
  return (
    <motion.div
      className={className}
      initial={{ opacity: 0, y }}
      {...(onScroll
        ? { whileInView: visible, viewport: SCROLL_VIEWPORT }
        : { animate: visible })}
      transition={{ duration: 0.5, delay, ease: EASE }}
    >
      {children}
    </motion.div>
  );
}

export function Stagger({
  children,
  className,
  gap = 0.08,
  onScroll = false,
}: MotionBase & { gap?: number }) {
  return (
    <motion.div
      className={className}
      initial="hidden"
      {...(onScroll
        ? { whileInView: "show", viewport: SCROLL_VIEWPORT }
        : { animate: "show" })}
      variants={{
        hidden: {},
        show: { transition: { staggerChildren: gap } },
      }}
    >
      {children}
    </motion.div>
  );
}

export function StaggerItem({
  children,
  className,
}: {
  children: ReactNode;
  className?: string;
}) {
  return (
    <motion.div
      className={className}
      variants={{
        hidden: { opacity: 0, y: 16 },
        show: { opacity: 1, y: 0, transition: { duration: 0.5, ease: EASE } },
      }}
    >
      {children}
    </motion.div>
  );
}
