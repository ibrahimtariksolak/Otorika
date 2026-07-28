class HealthPassport {
  final String id;
  final String vehicleId;
  final int score;

  const HealthPassport({required this.id, required this.vehicleId, required this.score});

  factory HealthPassport.fromJson(Map<String, dynamic> json) {
    return HealthPassport(
      id: json['id'] as String,
      vehicleId: json['vehicle_id'] as String,
      score: json['score'] as int,
    );
  }
}
