import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/api/api_exception.dart';
import '../../core/models/dtc.dart';
import '../../core/providers/api_provider.dart';
import '../../core/providers/auth_provider.dart';
import '../../core/theme/app_theme.dart';

/// Kronik ariza kartlarinin altina eklenen "ben de yasadim / yasamadim"
/// oylama seridi.
///
/// Neden bu akis: kronik ariza veritabaninin soguk baslangic problemi var.
/// Bos bir forma ariza metni yazdirmak yuksek surtunmeli bir istektir;
/// mevcut bir kayda tek dokunusla oy vermek dusuk. Topluluk katmaninin
/// ilk adimi bu yuzden serbest metin degil, bu buton.
///
/// Oy istegi ancak kullanici DOKUNDUGUNDA atilir. Sayilar ilk acilista
/// yuklenmez -- 20 kartlik bir listede 20 ekstra istek anlamina gelirdi;
/// bunun yerine kart ilk kez etkilesime girdiginde yuklenir.
class ConfirmationBar extends ConsumerStatefulWidget {
  final String issueId;

  /// Kaydin kaynak dogrulama sayisi (NHTSA sikayet sayisi vb.). Kullanici
  /// oylarindan AYRI gosterilir -- ikisini tek sayaca karistirmak "bu sayi
  /// nereden geliyor" sorusunu cevaplanamaz hale getirirdi.
  final int sourceVerificationCount;

  const ConfirmationBar({
    super.key,
    required this.issueId,
    this.sourceVerificationCount = 0,
  });

  @override
  ConsumerState<ConfirmationBar> createState() => _ConfirmationBarState();
}

class _ConfirmationBarState extends ConsumerState<ConfirmationBar> {
  ConfirmationStats? _stats;
  bool _busy = false;

  Future<void> _vote(String vote) async {
    final token = ref.read(authProvider).token;
    if (token == null) {
      _showLoginHint();
      return;
    }
    if (_busy) return;

    HapticFeedback.selectionClick();
    setState(() => _busy = true);
    try {
      final api = ref.read(apiClientProvider);
      // Ayni oya tekrar basmak oyu geri ceker -- kullanici fikrini
      // degistirdiginde ya da yanlislikla bastiginda cikis yolu olmali.
      if (_stats?.myVote == vote) {
        await api.removeConfirmation(issueId: widget.issueId, token: token);
        final fresh = await api.confirmationStats(widget.issueId, token: token);
        if (mounted) setState(() => _stats = fresh);
      } else {
        final fresh = await api.setConfirmation(
          issueId: widget.issueId,
          vote: vote,
          token: token,
        );
        if (mounted) setState(() => _stats = fresh);
      }
    } on ApiException catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(e.message)),
        );
      }
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  void _showLoginHint() {
    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(content: Text('Oy vermek için giriş yapman gerekiyor.')),
    );
  }

  @override
  Widget build(BuildContext context) {
    final colors = context.appColors;
    final stats = _stats;
    final myVote = stats?.myVote;

    return Padding(
      padding: const EdgeInsets.only(top: 12),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Divider(height: 1, color: colors.border),
          const SizedBox(height: 10),
          Row(
            children: [
              Expanded(
                child: Text(
                  'Bu aracı kullandın mı?',
                  style: TextStyle(fontSize: 12, color: colors.foregroundMuted),
                ),
              ),
              if (widget.sourceVerificationCount > 0)
                Text(
                  '${widget.sourceVerificationCount} kaynak bildirimi',
                  style: TextStyle(fontSize: 11, color: colors.foregroundMuted),
                ),
            ],
          ),
          const SizedBox(height: 8),
          Row(
            children: [
              _VoteButton(
                icon: Icons.check_circle_outline_rounded,
                label: 'Ben de yaşadım',
                count: stats?.experiencedCount,
                selected: myVote == ConfirmationVote.experienced,
                color: colors.danger,
                onTap: _busy ? null : () => _vote(ConfirmationVote.experienced),
              ),
              const SizedBox(width: 8),
              _VoteButton(
                icon: Icons.remove_circle_outline_rounded,
                label: 'Yaşamadım',
                count: stats?.notExperiencedCount,
                selected: myVote == ConfirmationVote.notExperienced,
                color: colors.success,
                onTap: _busy ? null : () => _vote(ConfirmationVote.notExperienced),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

class _VoteButton extends StatelessWidget {
  final IconData icon;
  final String label;

  /// null = sayilar henuz yuklenmedi (kullanici hic dokunmadi).
  final int? count;
  final bool selected;
  final Color color;
  final VoidCallback? onTap;

  const _VoteButton({
    required this.icon,
    required this.label,
    required this.count,
    required this.selected,
    required this.color,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    final colors = context.appColors;
    return Expanded(
      child: Material(
        color: selected ? color.withValues(alpha: 0.12) : colors.surfaceMuted,
        borderRadius: BorderRadius.circular(10),
        child: InkWell(
          borderRadius: BorderRadius.circular(10),
          onTap: onTap,
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 9),
            child: Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                Icon(
                  icon,
                  size: 15,
                  color: selected ? color : colors.foregroundMuted,
                ),
                const SizedBox(width: 6),
                Flexible(
                  child: Text(
                    label,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: TextStyle(
                      fontSize: 12,
                      fontWeight: selected ? FontWeight.w600 : FontWeight.w500,
                      color: selected ? color : colors.foregroundMuted,
                    ),
                  ),
                ),
                if (count != null && count! > 0) ...[
                  const SizedBox(width: 5),
                  Text(
                    '$count',
                    style: TextStyle(
                      fontSize: 12,
                      fontWeight: FontWeight.w700,
                      color: selected ? color : colors.foregroundMuted,
                    ),
                  ),
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }
}
