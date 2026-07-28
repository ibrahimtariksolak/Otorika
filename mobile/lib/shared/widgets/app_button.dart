import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

/// Web'deki Button bileseninin (frontend/src/components/ui/Button.tsx)
/// mobil karsiligi -- loading durumunda spinner gosterir, disabled olur.
class AppButton extends StatelessWidget {
  final String label;
  final VoidCallback? onPressed;
  final bool loading;
  final IconData? icon;

  const AppButton({
    super.key,
    required this.label,
    required this.onPressed,
    this.loading = false,
    this.icon,
  });

  @override
  Widget build(BuildContext context) {
    // Spinner rengi butonun onPrimary'sinden okunur -- koyu temada onPrimary
    // siyah olduğu için sabit Colors.white kullanmak spinner'ı görünmez
    // kılıyordu; artık her iki temada da doğru kontrastta.
    final onPrimary = Theme.of(context).colorScheme.onPrimary;
    return AnimatedOpacity(
      opacity: onPressed == null && !loading ? 0.5 : 1,
      duration: const Duration(milliseconds: 150),
      child: ElevatedButton(
        onPressed: loading
            ? null
            : onPressed == null
                ? null
                : () {
                    HapticFeedback.lightImpact();
                    onPressed!();
                  },
        child: AnimatedSwitcher(
          duration: const Duration(milliseconds: 180),
          child: loading
              ? SizedBox(
                  key: const ValueKey('loading'),
                  height: 20,
                  width: 20,
                  child: CircularProgressIndicator(strokeWidth: 2.4, color: onPrimary),
                )
              : Row(
                  key: const ValueKey('label'),
                  mainAxisAlignment: MainAxisAlignment.center,
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    if (icon != null) ...[Icon(icon, size: 18), const SizedBox(width: 8)],
                    Text(label),
                  ],
                ),
        ),
      ),
    );
  }
}
