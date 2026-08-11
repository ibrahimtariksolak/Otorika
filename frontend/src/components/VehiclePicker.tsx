"use client";

import { useMemo } from "react";
import { Info } from "lucide-react";
import { Autocomplete } from "@/components/ui/Autocomplete";
import {
  CAR_TREE,
  TREE_BRANDS,
  enginesOf,
  modelsOf,
  yearsOf,
} from "@/lib/car-tree";
import { MIN_MODEL_YEAR, maxModelYear } from "@/lib/model-year";

export interface VehicleSelection {
  brand: string;
  model: string;
  engine_code: string;
  year: string;
}

interface VehiclePickerProps {
  value: VehicleSelection;
  onChange: (next: VehicleSelection) => void;
  /** Model yılı zorunlu mu? Raporda opsiyonel, araç kaydında zorunlu. */
  yearRequired?: boolean;
}

/**
 * Kademeli araç seçimi: marka → model → motor → yıl.
 *
 * NEDEN KADEMELİ
 *
 * Alanlar eskiden birbirinden bağımsızdı ve kullanıcı var olmayan
 * kombinasyonlar kurabiliyordu: "Chevrolet 308 / 1.0 Boosterjet" ya da
 * "Suzuki Vitara / model yılı 2030". Sorgu çalışıyor ama sonuç kaçınılmaz
 * olarak "veri yok" oluyordu -- kullanıcı da bunu veritabanı eksikliği
 * sanıyordu. Oysa sorun kendi girdisindeydi ve arayüz bunu söylemiyordu.
 *
 * Her seviye bir öncekini daraltır: modeller seçilen markanın, motorlar
 * seçilen modelin, yıllar seçilen motorun üretim aralığındandır.
 *
 * NEDEN KATI DEĞİL
 *
 * Ağaç yalnızca hakkında kaydımız olan araçları kapsıyor. Örneğin Suzuki
 * Vitara için elimizde 1.3 DDiS var ama gerçekte satılan 1.4 Boosterjet
 * yok. Seçimi ağaca katı bağlasaydık kullanıcı gerçek aracını hiç
 * soramazdı. Bu yüzden her seviyede "listede yok" seçeneği var: ağaç
 * geçersiz kombinasyonu ZORLAŞTIRIR, meşru sorguyu ENGELLEMEZ.
 */
export function VehiclePicker({
  value,
  onChange,
  yearRequired = false,
}: VehiclePickerProps) {
  const brandInTree = value.brand in CAR_TREE;
  const models = useMemo(
    () => (brandInTree ? modelsOf(value.brand) : []),
    [brandInTree, value.brand]
  );
  const modelInTree = brandInTree && value.model in (CAR_TREE[value.brand] ?? {});
  const engines = useMemo(
    () => (modelInTree ? enginesOf(value.brand, value.model) : []),
    [modelInTree, value.brand, value.model]
  );
  const engineInTree =
    modelInTree &&
    value.engine_code in (CAR_TREE[value.brand]?.[value.model]?.engines ?? {});

  /**
   * Yıl listesi MODEL seçilince dolar, motor beklenmez.
   *
   * Motor adları yalnızca editoryal seed'den geliyor ve modellerin
   * çoğunda (551'de 430) hiç motor kaydı yok. Yılı motora bağlı bıraksaydık
   * o modellerde yıl seçimi hiç açılmazdı -- kullanıcı aracını bulup yine
   * ilerleyemezdi. Motor biliniyorsa onun aralığı, bilinmiyorsa modelin
   * aralığı kullanılır.
   */
  const years = useMemo(
    () =>
      modelInTree
        ? yearsOf(value.brand, value.model, engineInTree ? value.engine_code : undefined)
        : [],
    [modelInTree, engineInTree, value.brand, value.model, value.engine_code]
  );

  /**
   * Üst seviye değişince ALT seviyeler temizlenir.
   *
   * Bu olmadan kullanıcı "Peugeot 308" seçip sonra markayı Chevrolet
   * yapınca model "308" olarak kalırdı -- tam da engellemek istediğimiz
   * hayalet kombinasyon.
   */
  function setBrand(brand: string) {
    onChange({ brand, model: "", engine_code: "", year: "" });
  }
  function setModel(model: string) {
    onChange({ ...value, model, engine_code: "", year: "" });
  }
  function setEngine(engine_code: string) {
    onChange({ ...value, engine_code, year: "" });
  }

  return (
    <div className="flex flex-col gap-4">
      <div className="grid gap-4 sm:grid-cols-2">
        <Autocomplete
          label="Marka"
          required
          placeholder="Marka seçin"
          suggestions={TREE_BRANDS}
          value={value.brand}
          onChange={setBrand}
        />

        {/* Marka seçilmeden model seçilemez: sıra kullanıcıya da
            görünür olmalı, yoksa boş listeyi hata sanır. */}
        <div>
          <Autocomplete
            label="Model"
            required
            placeholder={value.brand ? "Model seçin" : "Önce marka seçin"}
            suggestions={models}
            value={value.model}
            onChange={setModel}
            disabled={!value.brand}
          />
          {brandInTree && value.model && !modelInTree && (
            <p className="mt-1 text-xs text-foreground-dim">
              Bu model listemizde yok — sorgulayabilirsin ama kayıt
              bulunmayabilir.
            </p>
          )}
        </div>
      </div>

      <div>
        <Autocomplete
          label="Motor / donanım (opsiyonel)"
          placeholder={
            !value.model
              ? "Önce model seçin"
              : engines.length > 0
                ? "Motor seçin"
                : "Biliyorsanız yazın — boş bırakabilirsiniz"
          }
          suggestions={engines}
          value={value.engine_code}
          onChange={setEngine}
          disabled={!value.model}
        />
        {modelInTree && engines.length > 0 && !value.engine_code && (
          <p className="mt-1.5 flex gap-1.5 text-xs leading-relaxed text-foreground-muted">
            <Info size={13} className="mt-0.5 shrink-0 text-accent" />
            Aynı modelin 1.6 dizeli ile 2.0 benzinlisi tamamen farklı arızalar
            yaşar; motor seçimi rapor doğruluğunu belirgin artırır.
          </p>
        )}
        {/*
          Motor listesi boş olan model NORMAL: motor adları yalnızca
          editoryal seed'den geliyor ve 551 modelin 430'unda hiç yok.
          Bunu söylemezsek kullanıcı boş açılır listeyi arıza sanar ve
          zorunlu bir alanda takılıp kaldığını düşünür.
        */}
        {modelInTree && engines.length === 0 && (
          <p className="mt-1.5 text-xs leading-relaxed text-foreground-dim">
            Bu model için kayıtlı motor listemiz yok. Boş bırakırsanız
            modelin tüm kayıtları gösterilir.
          </p>
        )}
      </div>

      <div>
        <label className="mb-1.5 block text-sm font-medium text-foreground-secondary">
          Model yılı{yearRequired ? "" : " (opsiyonel)"}
        </label>

        {years.length > 0 ? (
          <>
            {/* Motor biliniyorsa yıl SEÇİLİR, yazılmaz. 2030 gibi bir
                değer artık girilemez çünkü listede yok. */}
            <select
              value={value.year}
              onChange={(e) => onChange({ ...value, year: e.target.value })}
              className="w-full rounded-lg border border-border-strong bg-surface-sunken px-3.5 py-2.5 text-sm shadow-[inset_0_1px_2px_rgba(0,0,0,0.3)] outline-none transition-all focus:border-brand focus:shadow-[inset_0_1px_2px_rgba(0,0,0,0.3),0_0_0_3px_rgba(0,227,160,0.15)]"
            >
              <option value="">Yıl seçin</option>
              {years.map((year) => (
                <option key={year} value={year}>
                  {year}
                </option>
              ))}
            </select>
            <p className="mt-1 text-xs text-foreground-dim">
              {engineInTree
                ? `${value.engine_code} motoru ${years[years.length - 1]}–${years[0]} arasında üretildi.`
                : `${value.model} için kayıtlarımız ${years[years.length - 1]}–${years[0]} aralığını kapsıyor.`}
            </p>
          </>
        ) : (
          // Motor ağaçta yoksa üretim yılını bilemeyiz; serbest giriş, ama
          // yine de imkânsız değerler engellenir.
          <>
            <input
              type="number"
              min={MIN_MODEL_YEAR}
              max={maxModelYear()}
              required={yearRequired}
              // Placeholder yalnizca "2018" yazdiginda kullanici bunu
              // girilmis bir deger sanabiliyordu; ne yapmasi gerektigini
              // soyleyen bir metin daha net.
              placeholder="Model yılı giriniz (ör. 2018)"
              value={value.year}
              onChange={(e) => onChange({ ...value, year: e.target.value })}
              className="w-full rounded-lg border border-border bg-surface-sunken px-3.5 py-2.5 text-sm shadow-[inset_0_1px_2px_rgba(0,0,0,0.3)] outline-none transition-all focus:border-brand focus:shadow-[inset_0_1px_2px_rgba(0,0,0,0.3),0_0_0_3px_rgba(0,227,160,0.15)]"
            />
            <p className="mt-1 text-xs text-foreground-dim">
              {MIN_MODEL_YEAR}–{maxModelYear()} arası bir yıl girin.
            </p>
          </>
        )}
      </div>
    </div>
  );
}
