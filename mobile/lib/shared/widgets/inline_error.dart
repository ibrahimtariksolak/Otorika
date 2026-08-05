import 'package:flutter/material.dart';
import 'package:flutter_animate/flutter_animate.dart';

/// Tam sayfa / bölüm seviyesindeki veri yükleme hataları için (ör. araç
/// listesi, teşhis geçmişi) -- ham "Araç yüklenemedi: Exception(...)" metni
/// yerine ikon + kısa açıklama + isteğe bağlı "Tekrar dene" aksiyonu.
/// Form doğrulama hataları için bunun yerine [ErrorBanner] kullanılır.
class InlineError extends StatelessWidget {
  final String message;
  final VoidCallback? onRetry;
  final EdgeInsetsGeometry padding;

  const InlineError({
    super.key,
    required this.message,
    this.onRetry,
    this.padding = const EdgeInsets.symmetric(vertical: 40, horizontal: 20),
  });

  /// `err.toString()`'i doğrudan kullanıcıya göstermek yerine buradan geçirin
  /// -- ApiException zaten temiz bir mesaj döndürür, ama Dart'ın varsayılan
  /// Exception.toString()'i "Exception: ..." öneki ekler; onu temizler.
  static String friendly(Object err) {
    final text = err.toString();
    return text.startsWith('Exception: ') ? text.substring('Exception: '.length) : text;
  }

  @override
  Widget build(BuildContext context) {
    final danger = Theme.of(context).colorScheme.error;
    return Padding(
      padding: padding,
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Container(
            width: 56,
            height: 56,
            decoration: BoxDecoration(color: danger.withValues(alpha: 0.1), shape: BoxShape.circle),
            child: Icon(Icons.cloud_off_rounded, size: 26, color: danger),
          ),
          const SizedBox(height: 14),
          Text(
            'Bir şeyler ters gitti',
            textAlign: TextAlign.center,
            style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w600),
          ),
          const SizedBox(height: 6),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 12),
            child: Text(
              message,
              textAlign: TextAlign.center,
              style: Theme.of(context).textTheme.bodySmall,
            ),
          ),
          if (onRetry != null) ...[
            const SizedBox(height: 16),
            TextButton.icon(
              onPressed: onRetry,
              icon: const Icon(Icons.refresh_rounded, size: 16),
              label: const Text('Tekrar dene'),
            ),
          ],
        ],
      ),
    ).animate().fadeIn(duration: 250.ms).slideY(begin: 0.04, end: 0, duration: 250.ms);
  }
}
