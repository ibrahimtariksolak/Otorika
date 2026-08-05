import 'chronic_issue.dart';

/// Backend'deki VehicleReportRead semasinin (app/schemas/vehicle_report.py)
/// mobil karsiligi -- satin alma oncesi rapor.
///
/// Raporun tamami backend'de veritabanindan deterministik uretilir; LLM
/// cagrisi yoktur. Yani ayni araca ait rapor her acilista aynidir ve her
/// iddianin arkasinda izlenebilir bir kronik ariza kaydi vardir.
class VehicleReport {
  final String brand;
  final String model;
  final String? engineCode;
  final int? year;
  final int? mileageKm;

  // PUAN YOK -- bilincli karar. Sikayet sayisi bir kesirin yalnizca PAYI;
  // kac aracin yolda oldugunu bilmeden skor, guvenilirligi degil SATIS
  // HACMINI olcuyordu. Dunyanin en cok satan otomobili en cok sikayeti de
  // toplar. Ayrintili gerekce: app/services/vehicle_report_service.py
  final List<ChronicIssue> knownIssues;
  final List<CategorySummary> categorySummaries;
  final List<ChronicIssue> topRisks;
  final List<String> sellerQuestions;
  final List<String> inspectionChecklist;

  /// Toplam kayit sayisi.
  final int issueCount;

  /// Secilen motora AIT kayit sayisi.
  final int engineSpecificCount;

  /// Motoru belirtilmemis, model geneline ait kayit sayisi. NHTSA
  /// verisinin %77'sinde motor kodu yok; bunlari "senin motorunun sorunu"
  /// gibi gostermek yaniltici olurdu.
  final int modelWideCount;

  /// Fren / suspansiyon gibi guvenlik sistemlerindeki kayit sayisi.
  final int safetyCriticalCount;

  final int totalVerifications;

  /// "low" | "medium" | "high" -- raporun kac kayda dayandiginin durust ozeti.
  /// Arayuzde gosterilir; az veriyle uretilmis bir raporu "kesin" gibi
  /// sunmamak icin.
  final String dataConfidence;

  const VehicleReport({
    required this.brand,
    required this.model,
    required this.engineCode,
    required this.year,
    required this.mileageKm,
    required this.knownIssues,
    required this.categorySummaries,
    required this.topRisks,
    required this.sellerQuestions,
    required this.inspectionChecklist,
    required this.issueCount,
    required this.engineSpecificCount,
    required this.modelWideCount,
    required this.safetyCriticalCount,
    required this.totalVerifications,
    required this.dataConfidence,
  });

  factory VehicleReport.fromJson(Map<String, dynamic> json) {
    List<ChronicIssue> issues(String key) => ((json[key] as List?) ?? const [])
        .map((i) => ChronicIssue.fromJson(i as Map<String, dynamic>))
        .toList();

    List<String> strings(String key) =>
        ((json[key] as List?) ?? const []).map((e) => e.toString()).toList();

    return VehicleReport(
      brand: json['brand'] as String,
      model: json['model'] as String,
      engineCode: json['engine_code'] as String?,
      year: json['year'] as int?,
      mileageKm: json['mileage_km'] as int?,
      knownIssues: issues('known_issues'),
      categorySummaries: ((json['category_summaries'] as List?) ?? const [])
          .map((c) => CategorySummary.fromJson(c as Map<String, dynamic>))
          .toList(),
      topRisks: issues('top_risks'),
      sellerQuestions: strings('seller_questions'),
      inspectionChecklist: strings('inspection_checklist'),
      issueCount: (json['issue_count'] as int?) ?? 0,
      engineSpecificCount: (json['engine_specific_count'] as int?) ?? 0,
      modelWideCount: (json['model_wide_count'] as int?) ?? 0,
      safetyCriticalCount: (json['safety_critical_count'] as int?) ?? 0,
      totalVerifications: (json['total_verifications'] as int?) ?? 0,
      dataConfidence: (json['data_confidence'] as String?) ?? 'low',
    );
  }
}

/// Bir sistemde KAC kayit oldugu -- puan DEGIL.
class CategorySummary {
  /// Makine okunur kategori anahtari: engine, transmission, suspension,
  /// electrical, brakes, fuel, body, other.
  final String category;

  /// Kullaniciya gosterilecek Turkce etiket (backend uretir).
  final String label;

  final int issueCount;

  /// Fren / suspansiyon: bu kategorilerdeki kayit, sayidan bagimsiz olarak
  /// vurgulanir -- yolda kalma degil KAZA riski.
  final bool safetyCritical;

  const CategorySummary({
    required this.category,
    required this.label,
    required this.issueCount,
    required this.safetyCritical,
  });

  factory CategorySummary.fromJson(Map<String, dynamic> json) {
    return CategorySummary(
      category: json['category'] as String,
      label: json['label'] as String,
      issueCount: json['issue_count'] as int,
      safetyCritical: (json['safety_critical'] as bool?) ?? false,
    );
  }
}
