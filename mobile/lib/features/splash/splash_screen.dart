import 'package:flutter/material.dart';
import 'package:flutter_animate/flutter_animate.dart';

class SplashScreen extends StatelessWidget {
  const SplashScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final brand = Theme.of(context).colorScheme.primary;
    return Scaffold(
      body: Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            SizedBox(
              width: 140,
              height: 140,
              child: Stack(
                alignment: Alignment.center,
                children: [
                  // Marka renginde yumuşak bir parıltı -- logonun arkasında
                  // hafif bir derinlik hissi verir.
                  Container(
                    width: 140,
                    height: 140,
                    decoration: BoxDecoration(
                      shape: BoxShape.circle,
                      gradient: RadialGradient(
                        colors: [brand.withValues(alpha: 0.18), brand.withValues(alpha: 0.0)],
                      ),
                    ),
                  ).animate().fadeIn(duration: 600.ms),
                  Container(
                    width: 64,
                    height: 64,
                    decoration: BoxDecoration(
                      color: brand.withValues(alpha: 0.12),
                      borderRadius: BorderRadius.circular(18),
                    ),
                    child: Icon(Icons.bolt_rounded, color: brand, size: 32),
                  ).animate().fadeIn(duration: 400.ms).scale(begin: const Offset(0.85, 0.85)),
                ],
              ),
            ),
            const SizedBox(height: 16),
            Text(
              'OtoIQ',
              style: Theme.of(context).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w600),
            ).animate().fadeIn(delay: 150.ms, duration: 400.ms),
            const SizedBox(height: 28),
            SizedBox(
              width: 22,
              height: 22,
              child: CircularProgressIndicator(strokeWidth: 2.4, color: brand),
            ).animate().fadeIn(delay: 300.ms),
          ],
        ),
      ),
    );
  }
}
