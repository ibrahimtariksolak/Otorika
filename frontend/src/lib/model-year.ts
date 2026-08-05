/**
 * Model yılı sınırları -- backend'deki `app/schemas/vehicle.py` ile AYNI.
 *
 * Neden burada da var: sunucu doğrulaması tek başına yeterli (istemci
 * atlatılabilir) ama kullanıcıyı 2098 yazıp gönderdikten sonra hata almaya
 * bırakmak kötü bir deneyim. Bu değerler sunucudaki kuralın kopyası, yerine
 * geçeni değil.
 *
 * Üst sınır çalışma anında hesaplanır: sabit yazılsa her yıl eskirdi.
 * Otomotivde model yılı takvimin bir yıl önünde gidebilir (2026'da 2027
 * model satılır), iki yıl önü gerçek değildir.
 */
export const MIN_MODEL_YEAR = 1950;

export function maxModelYear(): number {
  return new Date().getFullYear() + 1;
}

/** Seçim kutusu için yıl listesi -- yeniden eskiye. */
export function modelYearOptions(): number[] {
  const max = maxModelYear();
  return Array.from({ length: max - MIN_MODEL_YEAR + 1 }, (_, i) => max - i);
}

/** Kullanıcıya gösterilecek hata metni; boşsa değer geçerlidir. */
export function modelYearError(year: number | string | null | undefined): string | null {
  if (year === "" || year === null || year === undefined) return "Model yılı gerekli.";
  const value = Number(year);
  if (!Number.isInteger(value)) return "Model yılı tam sayı olmalı.";
  const max = maxModelYear();
  if (value < MIN_MODEL_YEAR || value > max) {
    return `Model yılı ${MIN_MODEL_YEAR}-${max} aralığında olmalı.`;
  }
  return null;
}
