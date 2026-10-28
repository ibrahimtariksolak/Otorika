import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import 'core/router/app_router.dart';
import 'core/theme/app_theme.dart';

void main() {
  runApp(const ProviderScope(child: OtorikaApp()));
}

class OtorikaApp extends ConsumerWidget {
  const OtorikaApp({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final GoRouter router = ref.watch(routerProvider);

    return MaterialApp.router(
      title: 'Otorika',
      debugShowCheckedModeBanner: false,
      // Uygulama tek koyu tema uzerine tasarlandi (bkz. app_theme.dart).
      // Sistem acik temadayken bile koyu kalir; turetilmis bir acik tema,
      // tasarimla birebir olmayan bir yorum olurdu.
      theme: AppTheme.dark,
      darkTheme: AppTheme.dark,
      themeMode: ThemeMode.dark,
      routerConfig: router,
    );
  }
}
