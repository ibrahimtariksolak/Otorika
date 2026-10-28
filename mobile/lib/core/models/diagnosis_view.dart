import 'chronic_issue.dart';

/// Teshis sonucunun ekranda gosterilen kismi.
///
/// Kayitli teshis (DiagnosisResult) ve kaydedilmeyen hizli teshis
/// (QuickDiagnosisResult) ayni gorunumu paylasir; iki ayri ekran kodu
/// olsaydi "bu bir on teshistir" uyarisi birinde guncellenip digerinde
/// unutulurdu.
abstract interface class DiagnosisView {
  String get status;
  String? get llmDiagnosis;
  List<String>? get probableCauses;
  String? get confidence;
  double? get estimatedCostMinTry;
  double? get estimatedCostMaxTry;
  String? get urgencyLevel;
  ChronicIssue? get matchedChronicIssue;
}
