import 'chronic_issue.dart';
import 'diagnosis_view.dart';

/// Garaja eklenmeden alinan teshis. `id` yok: sunucu hicbir sey saklamaz.
class QuickDiagnosisResult implements DiagnosisView {
  @override
  final String status;
  @override
  final String? llmDiagnosis;
  @override
  final List<String>? probableCauses;
  @override
  final String? confidence;
  @override
  final double? estimatedCostMinTry;
  @override
  final double? estimatedCostMaxTry;
  @override
  final String? urgencyLevel;
  @override
  final ChronicIssue? matchedChronicIssue;

  const QuickDiagnosisResult({
    required this.status,
    this.llmDiagnosis,
    this.probableCauses,
    this.confidence,
    this.estimatedCostMinTry,
    this.estimatedCostMaxTry,
    this.urgencyLevel,
    this.matchedChronicIssue,
  });

  factory QuickDiagnosisResult.fromJson(Map<String, dynamic> json) {
    return QuickDiagnosisResult(
      status: json['status'] as String,
      llmDiagnosis: json['llm_diagnosis'] as String?,
      probableCauses: (json['probable_causes'] as List<dynamic>?)?.cast<String>(),
      confidence: json['confidence'] as String?,
      estimatedCostMinTry: (json['estimated_cost_min_try'] as num?)?.toDouble(),
      estimatedCostMaxTry: (json['estimated_cost_max_try'] as num?)?.toDouble(),
      urgencyLevel: json['urgency_level'] as String?,
      matchedChronicIssue: json['matched_chronic_issue'] != null
          ? ChronicIssue.fromJson(json['matched_chronic_issue'] as Map<String, dynamic>)
          : null,
    );
  }
}
