/// Bakim kaydi ve sorgulama gecmisi modelleri.
///
/// Backend karsiliklari: app/schemas/maintenance.py

/// Bakim turu. Anahtarlar backend'deki MaintenanceType enum degerleriyle
/// birebir ayni olmali -- API'ye bu string gonderiliyor.
class MaintenanceType {
  static const periodic = 'periodic';
  static const engine = 'engine';
  static const transmission = 'transmission';
  static const brakes = 'brakes';
  static const suspension = 'suspension';
  static const electrical = 'electrical';
  static const tires = 'tires';
  static const inspection = 'inspection';
  static const insurance = 'insurance';
  static const other = 'other';

  /// Arayuzde gosterilecek Turkce etiketler ve secim sirasi.
  static const labels = <String, String>{
    periodic: 'Periyodik bakım',
    engine: 'Motor',
    transmission: 'Şanzıman / debriyaj',
    brakes: 'Fren',
    suspension: 'Süspansiyon',
    electrical: 'Elektrik',
    tires: 'Lastik',
    inspection: 'Muayene',
    insurance: 'Sigorta / kasko',
    other: 'Diğer',
  };

  static String label(String key) => labels[key] ?? key;
}

class MaintenanceRecord {
  final String id;
  final String vehicleId;
  final String type;
  final String title;
  final DateTime performedOn;
  final int? mileageKm;
  final double? costTry;
  final String? serviceName;
  final String? notes;

  const MaintenanceRecord({
    required this.id,
    required this.vehicleId,
    required this.type,
    required this.title,
    required this.performedOn,
    required this.mileageKm,
    required this.costTry,
    required this.serviceName,
    required this.notes,
  });

  factory MaintenanceRecord.fromJson(Map<String, dynamic> json) {
    return MaintenanceRecord(
      id: json['id'] as String,
      vehicleId: json['vehicle_id'] as String,
      type: json['type'] as String,
      title: json['title'] as String,
      performedOn: DateTime.parse(json['performed_on'] as String),
      mileageKm: json['mileage_km'] as int?,
      costTry: (json['cost_try'] as num?)?.toDouble(),
      serviceName: json['service_name'] as String?,
      notes: json['notes'] as String?,
    );
  }
}

class MaintenanceSummary {
  final int recordCount;
  final double totalCostTry;
  final DateTime? lastPerformedOn;
  final int? lastMileageKm;

  const MaintenanceSummary({
    required this.recordCount,
    required this.totalCostTry,
    required this.lastPerformedOn,
    required this.lastMileageKm,
  });

  factory MaintenanceSummary.fromJson(Map<String, dynamic> json) {
    final last = json['last_performed_on'] as String?;
    return MaintenanceSummary(
      recordCount: (json['record_count'] as int?) ?? 0,
      totalCostTry: (json['total_cost_try'] as num?)?.toDouble() ?? 0,
      lastPerformedOn: last == null ? null : DateTime.parse(last),
      lastMileageKm: json['last_mileage_km'] as int?,
    );
  }
}

/// Satin alma oncesi rapor sorgusunun ozeti.
///
/// Raporun kendisi saklanmaz; bu kayda dokununca rapor GUNCEL veriyle
/// yeniden hesaplanir. Veritabani buyudukce eski sorgu da iyilesir.
class ReportQuery {
  final String id;
  final String brand;
  final String model;
  final String? engineCode;
  final int? year;
  final int? mileageKm;
  final int overallScore;
  final String verdict;
  final int issueCount;
  final DateTime createdAt;

  const ReportQuery({
    required this.id,
    required this.brand,
    required this.model,
    required this.engineCode,
    required this.year,
    required this.mileageKm,
    required this.overallScore,
    required this.verdict,
    required this.issueCount,
    required this.createdAt,
  });

  factory ReportQuery.fromJson(Map<String, dynamic> json) {
    return ReportQuery(
      id: json['id'] as String,
      brand: json['brand'] as String,
      model: json['model'] as String,
      engineCode: json['engine_code'] as String?,
      year: json['year'] as int?,
      mileageKm: json['mileage_km'] as int?,
      overallScore: json['overall_score'] as int,
      verdict: json['verdict'] as String,
      issueCount: (json['issue_count'] as int?) ?? 0,
      createdAt: DateTime.parse(json['created_at'] as String),
    );
  }
}
