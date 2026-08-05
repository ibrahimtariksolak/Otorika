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

  final int overallScore;

  /// "alinabilir" | "pazarlikla_alinir" | "dikkatli_olun" | "veri_yok"
  final String verdict;
  final String verdictReason;

  final List<ChronicIssue> knownIssues;
  final List<CategoryScore> categoryScores;
  final List<ChronicIssue> topRisks;
  final List<String> sellerQuestions;
  final List<String> inspectionChecklist;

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
    required this.overallScore,
    required this.verdict,
    required this.verdictReason,
    required this.knownIssues,
    required this.categoryScores,
    required this.topRisks,
    required this.sellerQuestions,
    required this.inspectionChecklist,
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
      overallScore: json['overall_score'] as int,
      verdict: json['verdict'] as String,
      verdictReason: json['verdict_reason'] as String,
      knownIssues: issues('known_issues'),
      categoryScores: ((json['category_scores'] as List?) ?? const [])
          .map((c) => CategoryScore.fromJson(c as Map<String, dynamic>))
          .toList(),
      topRisks: issues('top_risks'),
      sellerQuestions: strings('seller_questions'),
      inspectionChecklist: strings('inspection_checklist'),
      totalVerifications: (json['total_verifications'] as int?) ?? 0,
      dataConfidence: (json['data_confidence'] as String?) ?? 'low',
    );
  }
}

class CategoryScore {
  /// Makine okunur kategori anahtari: engine, transmission, suspension,
  /// electrical, brakes, fuel, body, other.
  final String category;

  /// Kullaniciya gosterilecek Turkce etiket (backend uretir).
  final String label;

  /// 0-100, yuksek = iyi. `null` ise veritabaninda bu sisteme ait KAYIT YOK.
  ///
  /// Bu 100 ile ayni sey DEGILDIR: 100 "tarandi, temiz cikti", null ise
  /// "hakkinda bilgimiz yok". Arayuz ikisini ayirt etmeli -- veri
  /// eksikligini aracin lehine yorumlamak yaniltici olur.
  final int? score;
  final int issueCount;

  const CategoryScore({
    required this.category,
    required this.label,
    required this.score,
    required this.issueCount,
  });

  factory CategoryScore.fromJson(Map<String, dynamic> json) {
    return CategoryScore(
      category: json['category'] as String,
      label: json['label'] as String,
      score: json['score'] as int?,
      issueCount: json['issue_count'] as int,
    );
  }
}
