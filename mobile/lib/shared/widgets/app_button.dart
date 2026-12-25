import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../../core/theme/app_theme.dart';

/// Web'deki Button bileseninin (frontend/src/components/ui/Button.tsx)
/// mobil karsiligi -- loading durumunda spinner gosterir, disabled olur.
///
/// Zemin marka renginden koyuya bir degrade ve etrafinda ince bir parlama
/// tasir -- web tarafinda ayni gerekce: duz dolgu koyu zeminden yeterince
/// ayrismiyordu, marka rengi "kendinden isikli" tasarlanmisti. ElevatedButton
/// govdesi seffaf birakilip degrade/golge disaridan bir Container ile
/// veriliyor; Material'in kendi duz golgesi (elevation) bu yuzden 0.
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
    final enabled = onPressed != null && !loading;

    return AnimatedOpacity(
      opacity: enabled ? 1 : 0.5,
      duration: const Duration(milliseconds: 150),
      // Duz turuncu dolgu + 1px koyu turuncu cerceve (web'deki birincil
      // buton). Gradyan ve parlama kaldirildi.
      child: DecoratedBox(
        decoration: BoxDecoration(
          borderRadius: BorderRadius.circular(AppRadius.field),
          color: AppColors.accent,
          border: Border.all(color: AppColors.accentDeep),
        ),
        child: ElevatedButton(
          style: ElevatedButton.styleFrom(
            backgroundColor: Colors.transparent,
            shadowColor: Colors.transparent,
            disabledBackgroundColor: Colors.transparent,
          ),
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
      ),
    );
  }
}
