import 'package:flutter_riverpod/flutter_riverpod.dart';

/// Garaja eklenmesi istenen ama henuz kaydedilmemis arac.
///
/// Hizli teshis sonucundaki "garajina ekle" daveti aracin bilgisini buraya
/// birakir. Kullanici once kayit/giris yapmak zorundaysa bilgi bu akis
/// boyunca kaybolmaz: router oturum acildiginda taslak varsa dogrudan
/// arac formuna gider, form da taslakla dolar. Kullanicinin az once girdigi
/// bilgiyi ikinci kez istemek davetin kendisini anlamsiz kilardi.
class VehicleDraft {
  final String brand;
  final String model;
  final String? engineCode;
  final int? year;
  final int? mileageKm;

  const VehicleDraft({
    required this.brand,
    required this.model,
    this.engineCode,
    this.year,
    this.mileageKm,
  });
}

final vehicleDraftProvider = StateProvider<VehicleDraft?>((ref) => null);
