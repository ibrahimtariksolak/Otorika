import 'package:flutter/material.dart';
import 'package:flutter_animate/flutter_animate.dart';

/// Formlarda tekrar eden "düz kırmızı metin" hata gösterimini standartlaştırır
/// -- ikon + yumuşak tonlu arka plan, web'deki hata banner'ının (frontend'de
/// kullanılan kırmızı-tonlu uyarı kutuları) mobil karşılığı.
class ErrorBanner extends StatelessWidget {
  final String message;

  const ErrorBanner({super.key, required this.message});

  @override
  Widget build(BuildContext context) {
    final danger = Theme.of(context).colorScheme.error;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
      decoration: BoxDecoration(
        color: danger.withValues(alpha: 0.08),
        borderRadius: BorderRadius.circular(10),
        border: Border.all(color: danger.withValues(alpha: 0.25)),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(Icons.error_outline_rounded, size: 18, color: danger),
          const SizedBox(width: 10),
          Expanded(
            child: Text(
              message,
              style: TextStyle(color: danger, fontSize: 13, height: 1.35),
            ),
          ),
        ],
      ),
    ).animate().fadeIn(duration: 200.ms).slideY(begin: -0.15, end: 0, duration: 200.ms);
  }
}
