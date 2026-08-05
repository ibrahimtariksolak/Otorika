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

    final brandInTree = carTree.containsKey(value.brand);
    final models = brandInTree ? modelsOf(value.brand) : <String>[];
    final modelInTree =
        brandInTree && (carTree[value.brand]?.containsKey(value.model) ?? false);
    final engines = modelInTree ? enginesOf(value.brand, value.model) : <String>[];
    final engineInTree = modelInTree &&
        (carTree[value.brand]?[value.model]?.containsKey(value.engineCode) ?? false);
    final years =
        engineInTree ? yearsOf(value.brand, value.model, value.engineCode) : <int>[];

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
          label: 'Model',
          required: true,
          suggestions: models,
          initialValue: value.model,
          onChanged: (v) => onChanged(
            VehicleSelection(brand: value.brand, model: v),
          ),
        ),
        if (value.brand.isEmpty) ...[
          const SizedBox(height: 4),
          Text(
            'Önce marka seçin.',
            style: TextStyle(fontSize: 11.5, color: colors.foregroundDim),
          ),
        ],
        const SizedBox(height: 12),

        AutocompleteField(
          label: 'Motor / donanım',
          required: true,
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
        if (value.model.isEmpty) ...[
          const SizedBox(height: 4),
          Text(
            'Önce model seçin.',
            style: TextStyle(fontSize: 11.5, color: colors.foregroundDim),
          ),
        ],
        const SizedBox(height: 12),

        // Motor biliniyorsa yil SECILIR, yazilmaz -- 2030 gibi bir deger
        // artik girilemez cunku listede yok.
        if (years.isNotEmpty)
          _YearDropdown(
            years: years,
            value: value.year,
            engineLabel: value.engineCode,
            onChanged: (year) => onChanged(value.copyWith(year: year)),
          )
        else
          _YearFreeInput(
            value: value.year,
            required: yearRequired,
            onChanged: (year) => onChanged(
              year == null ? value.copyWith(clearYear: true) : value.copyWith(year: year),
            ),
          ),
      ],
    );
  }
}

class _YearDropdown extends StatelessWidget {
  final List<int> years;
  final int? value;
  final String engineLabel;
  final ValueChanged<int?> onChanged;

  const _YearDropdown({
    required this.years,
    required this.value,
    required this.engineLabel,
    required this.onChanged,
  });

  @override
  Widget build(BuildContext context) {
    final colors = context.appColors;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        DropdownButtonFormField<int>(
          // Secili deger listede yoksa (motor degismis olabilir) null
          // gostermek gerekir; aksi halde Flutter assert atar.
          value: years.contains(value) ? value : null,
          decoration: const InputDecoration(labelText: 'Model yılı'),
          items: [
            for (final year in years)
              DropdownMenuItem(value: year, child: Text('$year')),
          ],
          onChanged: onChanged,
        ),
        const SizedBox(height: 4),
        Text(
          '$engineLabel motoru ${years.last}–${years.first} arasında üretildi.',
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
            hintText: '2018',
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
