import 'chronic_issue.dart';

class DiagnosisResult {
  final String id;
  final String vehicleId;
  final String userDescription;
  final String? matchedChronicIssueId;
  final ChronicIssue? matchedChronicIssue;
  final String? llmDiagnosis;
  final List<String>? probableCauses;
  final String? confidence;
  final bool? basedOnKnownChronicIssue;
  final double? estimatedCostMinTry;
  final double? estimatedCostMaxTry;
  final String? urgencyLevel;
  final String status;

  const DiagnosisResult({
    required this.id,
    required this.vehicleId,
    required this.userDescription,
    required this.matchedChronicIssueId,
    required this.matchedChronicIssue,
    required this.llmDiagnosis,
    required this.probableCauses,
    required this.confidence,
    required this.basedOnKnownChronicIssue,
    required this.estimatedCostMinTry,
    required this.estimatedCostMaxTry,
    required this.urgencyLevel,
    required this.status,
  });

  factory DiagnosisResult.fromJson(Map<String, dynamic> json) {
    return DiagnosisResult(
      id: json['id'] as String,
      vehicleId: json['vehicle_id'] as String,
      userDescription: json['user_description'] as String,
      matchedChronicIssueId: json['matched_chronic_issue_id'] as String?,
      matchedChronicIssue: json['matched_chronic_issue'] != null
          ? ChronicIssue.fromJson(json['matched_chronic_issue'] as Map<String, dynamic>)
          : null,
      llmDiagnosis: json['llm_diagnosis'] as String?,
      probableCauses: (json['probable_causes'] as List<dynamic>?)?.cast<String>(),
      confidence: json['confidence'] as String?,
      basedOnKnownChronicIssue: json['based_on_known_chronic_issue'] as bool?,
      estimatedCostMinTry: (json['estimated_cost_min_try'] as num?)?.toDouble(),
      estimatedCostMaxTry: (json['estimated_cost_max_try'] as num?)?.toDouble(),
      urgencyLevel: json['urgency_level'] as String?,
      status: json['status'] as String,
    );
  }
}
