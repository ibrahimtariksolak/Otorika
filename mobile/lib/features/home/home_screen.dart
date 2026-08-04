import 'package:flutter/material.dart';
import 'package:flutter_animate/flutter_animate.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/providers/auth_provider.dart';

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

    final brand = Theme.of(context).colorScheme.primary;

    return Scaffold(
      appBar: AppBar(
        title: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Container(
              width: 28,
              height: 28,
              decoration: BoxDecoration(
                color: brand.withOpacity(0.12),
                borderRadius: BorderRadius.circular(8),
              ),
              child: Icon(Icons.bolt_rounded, color: brand, size: 16),
            ),
            const SizedBox(width: 10),
            const Text('OtoIQ'),
          ],
        ),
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
                  : 'AI destekli araç sağlığı',
              style: Theme.of(context).textTheme.headlineSmall?.copyWith(fontWeight: FontWeight.w600),
            ).animate().fadeIn(duration: 300.ms),
            const SizedBox(height: 4),
            Text(
              isAuthenticated
                  ? (user?.email ?? '')
                  : 'Kronik arıza veritabanını ücretsiz araştır, araçlarını eklemek için hesap oluştur.',
              style: Theme.of(context).textTheme.bodySmall,
            ).animate().fadeIn(delay: 60.ms, duration: 300.ms),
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
                    subtitle: 'Kronik arızalar, risk skoru, satıcı soruları ve net karar',
                    onTap: () => context.push('/vehicle-report'),
                  ),
                  const SizedBox(height: 12),
                  _HomeTile(
                    icon: Icons.directions_car_filled_rounded,
                    title: 'Araçlarım',
                    subtitle: isAuthenticated
                        ? 'Araç ekle, sağlık pasaportu ve AI teşhisi al'
                        : 'Giriş yaparak araçlarını ekle ve AI teşhisi al',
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
  final bool comingSoon;

  const _HomeTile({
    required this.icon,
    required this.title,
    required this.subtitle,
    this.onTap,
    this.comingSoon = false,
  });

  @override
  Widget build(BuildContext context) {
    return Card(
      child: ListTile(
        contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
        onTap: onTap,
        leading: CircleAvatar(
          backgroundColor: Theme.of(context).colorScheme.primary.withOpacity(0.12),
          foregroundColor: Theme.of(context).colorScheme.primary,
          child: Icon(icon, size: 20),
        ),
        title: Text(title, style: const TextStyle(fontWeight: FontWeight.w600)),
        subtitle: Text(subtitle),
        trailing: comingSoon
            ? const Chip(label: Text('Yakında'), visualDensity: VisualDensity.compact)
            : const Icon(Icons.chevron_right_rounded),
      ),
    ).animate().fadeIn(duration: 300.ms).slideY(begin: 0.05, end: 0);
  }
}
