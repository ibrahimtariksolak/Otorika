import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/providers/auth_provider.dart';
import '../../core/theme/app_theme.dart';
import '../../shared/widgets/app_card.dart';
import '../../shared/widgets/otorika_logo.dart';

/// Web'deki gibi: hesap acmadan gezilebilen ortak bir ana ekran. Kisisel
/// ozellikler (Araclarim ve alt sayfalari) icin router zaten giris ister
/// (bkz. core/router/app_router.dart -- isProtected kontrolu); burada sadece
/// giris yapmis/yapmamis kullaniciya gore ust kisim degisir.
class HomeScreen extends ConsumerWidget {
  const HomeScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final auth = ref.watch(authProvider);
    final user = auth.user;
    final isAuthenticated = auth.isAuthenticated;

    return Scaffold(
      appBar: AppBar(
        title: const OtorikaWordmark(height: 15),
        actions: [
          if (isAuthenticated)
            IconButton(
              icon: const Icon(Icons.logout_rounded),
              tooltip: 'Çıkış yap',
              onPressed: () => _confirmLogout(context, ref),
            )
          else
            TextButton(
              onPressed: () => context.push('/login'),
              child: const Text('Giriş yap'),
            ),
        ],
      ),
      body: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              isAuthenticated
                  ? 'Merhaba, ${user?.fullName.split(' ').first ?? ''}'
                  : 'Almadan önce bil',
              style: AppTheme.display(26, letterSpacing: -0.8),
            ),
            const SizedBox(height: 6),
            Text(
              isAuthenticated
                  ? (user?.email ?? '')
                  : 'Bir modelin bilinen kronik arızalarını ve resmî muayene istatistiklerini gör. Hesap gerekmez.',
              style: Theme.of(context).textTheme.bodySmall,
            ),
            const SizedBox(height: 28),
            Expanded(
              child: ListView(
                children: [
                  // Satin alma oncesi rapor en uste alindi: ikinci el alacak
                  // kullanici uygulamanin asil hedef kitlesi ve bu ekran
                  // digerlerinin ciktisini tek yerde birlestiriyor.
                  _HomeTile(
                    icon: Icons.assignment_outlined,
                    title: 'Satın alma öncesi rapor',
                    // PUAN VAAT EDILMIYOR: rapor 0-100 skoru ve "ALINABILIR /
                    // DIKKATLI OLUN" hukmunu birakti (bkz. alembic 0008).
                    // Arayuzun vaat ettigi sey, urunun verdigi seyle ayni
                    // olmali -- aksi hâlde kullanici bulamayacagi bir sey
                    // icin bu ekrana giriyor.
                    subtitle: 'Kronik arızalar sistemlere ayrılmış, satıcı soruları ve kontrol listesi',
                    onTap: () => context.push('/vehicle-report'),
                  ),
                  const SizedBox(height: 12),
                  _HomeTile(
                    icon: Icons.directions_car_filled_rounded,
                    title: 'Araçlarım',
                    subtitle: isAuthenticated
                        ? 'Araçların ve bakım kayıtların'
                        : 'Giriş yaparak araçlarını ekle, bakım kayıtlarını tut',
                    onTap: () => context.push('/vehicles'),
                  ),
                  const SizedBox(height: 12),
                  _HomeTile(
                    icon: Icons.search_rounded,
                    title: 'Kronik arıza veritabanı',
                    subtitle: 'Marka/model bazlı bilinen arızaları ara — hesap gerekmez',
                    onTap: () => context.push('/chronic-issues'),
                  ),
                  const SizedBox(height: 12),
                  _HomeTile(
                    icon: Icons.qr_code_2_rounded,
                    title: 'Arıza kodu sorgula',
                    subtitle: 'OBD cihazının okuduğu kodu çöz (ör. P0299)',
                    onTap: () => context.push('/dtc'),
                  ),
                  if (!isAuthenticated) ...[
                    const SizedBox(height: 24),
                    Center(
                      child: TextButton(
                        onPressed: () => context.push('/register'),
                        child: const Text('Hesap oluştur'),
                      ),
                    ),
                  ],
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}

/// Tek dokunuşla oturumun kapanmasını önlemek için basit bir onay
/// diyaloğu -- yanlışlıkla çıkış yapılmasının önüne geçer.
Future<void> _confirmLogout(BuildContext context, WidgetRef ref) async {
  final confirmed = await showDialog<bool>(
    context: context,
    builder: (context) => AlertDialog(
      title: const Text('Çıkış yap'),
      content: const Text('Oturumunu kapatmak istediğine emin misin?'),
      actions: [
        TextButton(
          onPressed: () => Navigator.of(context).pop(false),
          child: const Text('Vazgeç'),
        ),
        TextButton(
          onPressed: () => Navigator.of(context).pop(true),
          child: Text('Çıkış yap', style: TextStyle(color: Theme.of(context).colorScheme.error)),
        ),
      ],
    ),
  );
  if (confirmed == true) {
    ref.read(authProvider.notifier).logout();
  }
}

class _HomeTile extends StatelessWidget {
  final IconData icon;
  final String title;
  final String subtitle;
  final VoidCallback? onTap;

  // Burada bir `comingSoon` bayragi vardi: karta "Yakinda" rozeti basiyordu.
  // Ana ekrandaki her karta artik gercek bir ekran bagli, dolayisiyla bayrak
  // hicbir cagri tarafindan verilmiyordu. Kullanilmayan bir gorunum dali
  // zamanla yaniltir -- "bu ozellik hazir degil" izlenimi biraktigi hâlde
  // hicbir zaman gorunmezdi.
  const _HomeTile({
    required this.icon,
    required this.title,
    required this.subtitle,
    this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    final colors = context.appColors;

    return AppCard(
      onTap: onTap,
      child: Row(
        children: [
          // Ikon kutucugu (gradyan + cerceve) kaldirildi: simge bilgi
          // tasimiyor, yalnizca satiri taniyi kolaylastiriyor -- soluk ve sade.
          Icon(icon, size: 20, color: colors.foregroundDim),
          const SizedBox(width: 14),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(title, style: AppTheme.display(15.5)),
                const SizedBox(height: 3),
                Text(subtitle, style: Theme.of(context).textTheme.bodySmall),
              ],
            ),
          ),
          const SizedBox(width: 10),
          Icon(Icons.chevron_right_rounded, color: colors.foregroundDim, size: 20),
        ],
      ),
    );
  }
}
