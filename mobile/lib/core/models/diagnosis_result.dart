import 'chronic_issue.dart';
import 'diagnosis_view.dart';

class DiagnosisResult implements DiagnosisView {
  final String id;
  final String vehicleId;
  final String userDescription;
  final String? matchedChronicIssueId;
  @override
  final ChronicIssue? matchedChronicIssue;
  @override
  final String? llmDiagnosis;
  @override
  final List<String>? probableCauses;
  @override
  final String? confidence;
  final bool? basedOnKnownChronicIssue;
  @override
  final double? estimatedCostMinTry;
  @override
  final double? estimatedCostMaxTry;
  @override
  final String? urgencyLevel;
  @override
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
