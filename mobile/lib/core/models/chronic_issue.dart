class ChronicIssue {
  final String id;
  final String brand;
  final String model;
  final String? engineCode;
  final int? yearFrom;
  final int? yearTo;
  final String title;
  final String symptom;
  final String probableCause;
  final double? estimatedCostMinTry;
  final double? estimatedCostMaxTry;
  final String sourceType;
  final String confidence;

  /// Kaydin kac bagimsiz bildirime/sikayete dayandigi. Satin alma oncesi
  /// raporda gosterilir -- "12 dogrulama" ile "yapay zeka boyle diyor"
  /// arasindaki guven farki bu alanda.
  final int verificationCount;

  const ChronicIssue({
    required this.id,
    required this.brand,
    required this.model,
    required this.engineCode,
    required this.yearFrom,
    required this.yearTo,
    required this.title,
    required this.symptom,
    required this.probableCause,
    required this.estimatedCostMinTry,
    required this.estimatedCostMaxTry,
    required this.sourceType,
    required this.confidence,
    this.verificationCount = 0,
  });

  factory ChronicIssue.fromJson(Map<String, dynamic> json) {
    return ChronicIssue(
      id: json['id'] as String,
      brand: json['brand'] as String,
      model: json['model'] as String,
      engineCode: json['engine_code'] as String?,
      yearFrom: json['year_from'] as int?,
      yearTo: json['year_to'] as int?,
      title: json['title'] as String,
      symptom: json['symptom'] as String,
      probableCause: json['probable_cause'] as String,
      estimatedCostMinTry: (json['estimated_cost_min_try'] as num?)?.toDouble(),
      estimatedCostMaxTry: (json['estimated_cost_max_try'] as num?)?.toDouble(),
      sourceType: json['source_type'] as String,
      confidence: json['confidence'] as String,
      verificationCount: (json['verification_count'] as int?) ?? 0,
    );
  }
}

class ChronicIssueMatch {
  final ChronicIssue issue;
  final double? similarity;

  const ChronicIssueMatch({required this.issue, required this.similarity});

  factory ChronicIssueMatch.fromJson(Map<String, dynamic> json) {
    return ChronicIssueMatch(
      issue: ChronicIssue.fromJson(json['issue'] as Map<String, dynamic>),
      similarity: (json['similarity'] as num?)?.toDouble(),
    );
  }
}
