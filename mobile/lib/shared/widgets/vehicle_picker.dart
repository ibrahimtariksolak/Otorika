import 'package:flutter/material.dart';

import '../../core/data/car_tree.dart';
import '../../core/theme/app_theme.dart';
import 'autocomplete_field.dart';

/// Kullanicinin sectigi arac dortlusu.
class VehicleSelection {
  final String brand;
  final String model;
  final String engineCode;
  final int? year;

  const VehicleSelection({
    this.brand = '',
    this.model = '',
    this.engineCode = '',
    this.year,
  });

  VehicleSelection copyWith({
    String? brand,
    String? model,
    String? engineCode,
    int? year,
    bool clearYear = false,
  }) {
    return VehicleSelection(
      brand: brand ?? this.brand,
      model: model ?? this.model,
      engineCode: engineCode ?? this.engineCode,
      year: clearYear ? null : (year ?? this.year),
    );
  }
}

/// Model yili alt siniri -- backend'deki `app/schemas/vehicle.py` ile ayni.
const int minModelYear = 1950;

/// Ust sinir calisma aninda hesaplanir: sabit yazilsa her yil eskirdi.
/// Otomotivde model yili takvimin bir yil onunde gidebilir.
int maxModelYear() => DateTime.now().year + 1;

/// Kademeli arac secimi: marka -> model -> motor -> yil.
///
/// NEDEN KADEMELI
///
/// Alanlar eskiden birbirinden bagimsizdi ve kullanici var olmayan
/// kombinasyonlar kurabiliyordu: "Chevrolet 308 / 1.0 Boosterjet" ya da
/// "Suzuki Vitara / model yili 2030". Sorgu calisiyor ama sonuc kacinilmaz
/// olarak "veri yok" oluyordu -- kullanici da bunu veritabani eksikligi
/// saniyordu. Oysa sorun kendi girdisindeydi ve arayuz bunu soylemiyordu.
///
/// NEDEN KATI DEGIL
///
/// Agac yalnizca hakkinda kaydimiz olan araclari kapsiyor (or. Suzuki
/// Vitara icin 1.3 DDiS var ama gercekte satilan 1.4 Boosterjet yok).
/// Secimi agaca kati baglasaydik kullanici gercek aracini soramazdi:
/// alanlar serbest yazmaya da izin verir. Agac gecersiz kombinasyonu
/// ZORLASTIRIR, mesru sorguyu ENGELLEMEZ.
class VehiclePicker extends StatelessWidget {
  final VehicleSelection value;
  final ValueChanged<VehicleSelection> onChanged;

  /// Model yili zorunlu mu? Raporda opsiyonel, arac kaydinda zorunlu.
  final bool yearRequired;

  const VehiclePicker({
    super.key,
    required this.value,
    required this.onChanged,
    this.yearRequired = false,
  });

  @override
  Widget build(BuildContext context) {
    final colors = context.appColors;

    final brandInTree = carModelYears.containsKey(value.brand);
    final models = brandInTree ? modelsOf(value.brand) : <String>[];
    final modelInTree = brandInTree &&
        (carModelYears[value.brand]?.containsKey(value.model) ?? false);
    final engines = modelInTree ? enginesOf(value.brand, value.model) : <String>[];
    final engineInTree = modelInTree &&
        (carEngines[value.brand]?[value.model]?.containsKey(value.engineCode) ??
            false);

    // YIL LISTESI MODEL SECILINCE DOLAR, motor beklemez.
    //
    // Motor adlari yalnizca editoryal seed'den geliyor ve modellerin
    // cogunda (551'de 430) hic motor kaydi yok. Yili motora bagli
    // biraksaydik o modellerde yil secimi hic acilmazdi -- kullanici
    // aracini bulup yine ilerleyemezdi.
    final years = modelInTree
        ? yearsOf(value.brand, value.model, engineInTree ? value.engineCode : null)
        : <int>[];

    // COCUK SAYISI SABIT tutuluyor -- kosullu ekleme/cikarma YOK.
    //
    // Eskiden "Once marka secin" gibi ipuclari `if (...) ...[]` ile
    // listeye giriyor/cikiyordu. Marka secilince Column'un cocuk sayisi
    // degisiyor, ListView (sliver) icindeki element eslesmesi kayiyor ve
    // acik olan otomatik tamamlama katmani sahipsiz kaliyordu. Sonuc:
    //   '_dependents.isEmpty': is not true
    //   'child == null || indexOf(child) > index': is not true
    //   'attached': is not true
    // ve uygulama coküyordu.
    //
    // Ipuclari artik her zaman var; gosterilecek bir sey yoksa bos
    // SizedBox ciziliyor.
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        AutocompleteField(
          label: 'Marka',
          required: true,
          suggestions: treeBrands,
          initialValue: value.brand,
          // Ust seviye degisince ALT seviyeler temizlenir. Bu olmadan
          // kullanici "Peugeot 308" secip markayi Chevrolet yapinca model
          // "308" kalirdi -- tam da engellemek istedigimiz hayalet kombinasyon.
          onChanged: (v) => onChanged(VehicleSelection(brand: v)),
        ),
        const SizedBox(height: 12),

        AutocompleteField(
          // ANAHTAR KRITIK: marka degisince bu alan YENIDEN OLUSTURULMALI.
          // RawAutocomplete `initialValue`i yalnizca ilk yapimda okur ve
          // kendi denetleyicisini tutar; anahtar olmadan marka degisse bile
          // eski model metni ekranda kaliyordu.
          key: ValueKey('model-${value.brand}'),
          label: 'Model',
          required: true,
          suggestions: models,
          initialValue: value.model,
          onChanged: (v) => onChanged(
            VehicleSelection(brand: value.brand, model: v),
          ),
        ),
        _Hint(
          text: value.brand.isEmpty ? 'Önce marka seçin.' : '',
          color: colors.foregroundDim,
        ),
        const SizedBox(height: 12),

        AutocompleteField(
          key: ValueKey('engine-${value.brand}-${value.model}'),
          label: 'Motor / donanım (opsiyonel)',
          suggestions: engines,
          initialValue: value.engineCode,
          onChanged: (v) => onChanged(
            VehicleSelection(
              brand: value.brand,
              model: value.model,
              engineCode: v,
            ),
          ),
        ),
        // Motor listesi bos olan model NORMAL: motor adlari yalnizca
        // editoryal seed'den geliyor ve 551 modelin 430'unda hic yok.
        // Soylenmezse kullanici bos aciliri ariza sanar ve zorunlu bir
        // alanda takildigini dusunur.
        _Hint(
          text: value.model.isEmpty
              ? 'Önce model seçin.'
              : (modelInTree && engines.isEmpty
                  ? 'Bu model için kayıtlı motor listemiz yok. '
                      'Boş bırakırsanız modelin tüm kayıtları gösterilir.'
                  : ''),
          color: colors.foregroundDim,
        ),
        const SizedBox(height: 12),

        // Motor biliniyorsa yil SECILIR, yazilmaz -- 2030 gibi bir deger
        // artik girilemez cunku listede yok. Iki alan da AYNI konumda
        // duruyor; anahtar sayesinde gecis temiz oluyor.
        years.isNotEmpty
            ? _YearDropdown(
                key: ValueKey('year-${value.brand}-${value.model}-${value.engineCode}'),
                years: years,
                value: value.year,
                // Yil araligi motordan mi modelden mi geliyor? Aciklama
                // metni buna gore degismeli, yoksa motorsuz bir secimde
                // "boş motoru ... arasında üretildi" gibi bir cumle cikardi.
                rangeLabel: engineInTree
                    ? '${value.engineCode} motoru'
                    : '${value.model} kayıtlarımız',
                onChanged: (year) => onChanged(value.copyWith(year: year)),
              )
            : _YearFreeInput(
                // Anahtar YIL'I ICERMEZ: icerseydi her tus vurusunda alan
                // yeniden olusur ve imlec basa atlardi. Arac degisince
                // (gecmisten bir sorgu acildiginda) yenilenmesi yeterli.
                key: ValueKey(
                  'year-free-${value.brand}-${value.model}-${value.engineCode}',
                ),
                value: value.year,
                required: yearRequired,
                onChanged: (year) => onChanged(
                  year == null
                      ? value.copyWith(clearYear: true)
                      : value.copyWith(year: year),
                ),
              ),
      ],
    );
  }
}

/// Alanin altindaki kucuk ipucu. Metin bossa yer kaplamaz ama widget
/// agacindan DUSMEZ -- cocuk sayisinin sabit kalmasi icin (bkz. yukaridaki
/// cokme notu).
class _Hint extends StatelessWidget {
  final String text;
  final Color color;

  const _Hint({required this.text, required this.color});

  @override
  Widget build(BuildContext context) {
    if (text.isEmpty) return const SizedBox.shrink();
    return Padding(
      padding: const EdgeInsets.only(top: 4),
      child: Text(text, style: TextStyle(fontSize: 11.5, color: color)),
    );
  }
}

class _YearDropdown extends StatelessWidget {
  final List<int> years;
  final int? value;
  /// 'X motoru' ya da 'Y kayıtlarımız' -- araligin kaynagi.
  final String rangeLabel;
  final ValueChanged<int?> onChanged;

  const _YearDropdown({
    super.key,
    required this.years,
    required this.value,
    required this.rangeLabel,
    required this.onChanged,
  });

  @override
  Widget build(BuildContext context) {
    final colors = context.appColors;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        // DropdownButtonFormField.value yeni Flutter'da kullanimdan
        // kaldirildi ve yerine gelen `initialValue` yalnizca ILK degeri
        // belirliyor -- bize denetlenen (controlled) bir alan lazim.
        // InputDecorator + DropdownButton ayni gorunumu verir ve `value`
        // burada kullanimdan kaldirilmis degil.
        InputDecorator(
          decoration: const InputDecoration(labelText: 'Model yılı'),
          child: DropdownButtonHideUnderline(
            child: DropdownButton<int>(
              isExpanded: true,
              // Secili deger listede yoksa (motor degismis olabilir) null
              // gostermek gerekir; aksi halde Flutter assert atar.
              value: years.contains(value) ? value : null,
              hint: const Text('Yıl seçin'),
              items: [
                for (final year in years)
                  DropdownMenuItem(value: year, child: Text('$year')),
              ],
              onChanged: onChanged,
            ),
          ),
        ),
        const SizedBox(height: 4),
        Text(
          '$rangeLabel ${years.last}–${years.first} aralığını kapsıyor.',
          style: TextStyle(fontSize: 11.5, color: colors.foregroundDim),
        ),
      ],
    );
  }
}

class _YearFreeInput extends StatelessWidget {
  final int? value;
  final bool required;
  final ValueChanged<int?> onChanged;

  const _YearFreeInput({
    super.key,
    required this.value,
    required this.required,
    required this.onChanged,
  });

  @override
  Widget build(BuildContext context) {
    final colors = context.appColors;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        TextFormField(
          initialValue: value?.toString() ?? '',
          keyboardType: TextInputType.number,
          decoration: InputDecoration(
            labelText: required ? 'Model yılı' : 'Model yılı (opsiyonel)',
            hintText: 'Model yılı giriniz (ör. 2018)',
          ),
          onChanged: (text) => onChanged(int.tryParse(text.trim())),
          validator: (text) {
            final raw = (text ?? '').trim();
            if (raw.isEmpty) {
              return required ? 'Model yılı gerekli.' : null;
            }
            final year = int.tryParse(raw);
            if (year == null) return 'Model yılı sayı olmalı.';
            if (year < minModelYear || year > maxModelYear()) {
              return 'Model yılı $minModelYear-${maxModelYear()} aralığında olmalı.';
            }
            return null;
          },
        ),
        const SizedBox(height: 4),
        Text(
          '$minModelYear–${maxModelYear()} arası bir yıl girin.',
          style: TextStyle(fontSize: 11.5, color: colors.foregroundDim),
        ),
      ],
    );
  }
}
