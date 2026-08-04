import 'chronic_issue.dart';

/// OBD-II ariza kodu (DTC) cozumleme sonucu.
///
/// Backend karsiligi: app/schemas/dtc.py
class DtcResult {
  final String code;

  /// P | B | C | U -- sistem ailesi.
  final String system;
  final String systemLabel;

  /// true = jenerik (tum markalarda ayni anlam), false = ureticiye ozel.
  final bool isGeneric;
  final String subsystemLabel;

  final String title;
  final String description;
  final String urgency; // low | medium | high
  final String category;

  /// Kod sozlukte birebir var mi, yoksa kod yapisindan mi cikarildi.
  /// Arayuz bunu gostermeli -- yapisal bir cikarimi kesin bilgi gibi
  /// sunmak kullaniciyi yaniltir.
  final bool isKnown;

  final List<String> commonCauses;
  final List<ChronicIssueMatch> relatedIssues;

  const DtcResult({
    required this.code,
    required this.system,
    required this.systemLabel,
    required this.isGeneric,
    required this.subsystemLabel,
    required this.title,
    required this.description,
    required this.urgency,
    required this.category,
    required this.isKnown,
    required this.commonCauses,
    required this.relatedIssues,
  });

  factory DtcResult.fromJson(Map<String, dynamic> json) {
    return DtcResult(
      code: json['code'] as String,
      system: json['system'] as String,
      systemLabel: json['system_label'] as String,
      isGeneric: json['is_generic'] as bool? ?? true,
      subsystemLabel: json['subsystem_label'] as String,
      title: json['title'] as String,
      description: json['description'] as String,
      urgency: json['urgency'] as String,
      category: json['category'] as String,
      isKnown: json['is_known'] as bool? ?? false,
      commonCauses:
          ((json['common_causes'] as List?) ?? const []).map((e) => e.toString()).toList(),
      relatedIssues: ((json['related_issues'] as List?) ?? const [])
          .map((m) => ChronicIssueMatch.fromJson(m as Map<String, dynamic>))
          .toList(),
    );
  }
}

/// Bir kronik ariza kaydinin "ben de yasadim" oy ozeti.
class ConfirmationStats {
  final String chronicIssueId;
  final int experiencedCount;
  final int notExperiencedCount;

  /// Giris yapmis kullanicinin kendi oyu: 'experienced' | 'not_experienced' | null
  final String? myVote;

  const ConfirmationStats({
    required this.chronicIssueId,
    required this.experiencedCount,
    required this.notExperiencedCount,
    required this.myVote,
  });

  factory ConfirmationStats.fromJson(Map<String, dynamic> json) {
    return ConfirmationStats(
      chronicIssueId: json['chronic_issue_id'] as String,
      experiencedCount: (json['experienced_count'] as int?) ?? 0,
      notExperiencedCount: (json['not_experienced_count'] as int?) ?? 0,
      myVote: json['my_vote'] as String?,
    );
  }
}

class ConfirmationVote {
  static const experienced = 'experienced';
  static const notExperienced = 'not_experienced';
}
