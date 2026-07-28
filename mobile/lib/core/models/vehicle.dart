class Vehicle {
  final String id;
  final String ownerId;
  final String brand;
  final String model;
  final String? engineCode;
  final int year;
  final int mileageKm;
  final String? plate;
  final String? vin;

  const Vehicle({
    required this.id,
    required this.ownerId,
    required this.brand,
    required this.model,
    required this.engineCode,
    required this.year,
    required this.mileageKm,
    required this.plate,
    required this.vin,
  });

  factory Vehicle.fromJson(Map<String, dynamic> json) {
    return Vehicle(
      id: json['id'] as String,
      ownerId: json['owner_id'] as String,
      brand: json['brand'] as String,
      model: json['model'] as String,
      engineCode: json['engine_code'] as String?,
      year: json['year'] as int,
      mileageKm: json['mileage_km'] as int,
      plate: json['plate'] as String?,
      vin: json['vin'] as String?,
    );
  }
}
