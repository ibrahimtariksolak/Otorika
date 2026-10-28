// Girissiz hizli teshis ekrani.
//
// Sinanan uc vaat: (1) eksik girdide istek atilmaz, (2) basarili sonucun
// altinda garaj daveti cikar, (3) davet araci taslak olarak birakip kayda
// gider -- kayittan sonra router taslagi gorup arac formuna yonlendirir.

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:google_fonts/google_fonts.dart';

import 'package:otorika_mobile/core/api/api_client.dart';
import 'package:otorika_mobile/core/models/quick_diagnosis.dart';
import 'package:otorika_mobile/core/providers/api_provider.dart';
import 'package:otorika_mobile/core/providers/vehicle_draft_provider.dart';
import 'package:otorika_mobile/core/theme/app_theme.dart';
import 'package:otorika_mobile/features/diagnosis/quick_diagnosis_screen.dart';

class _FakeApi extends ApiClient {
  int calls = 0;

  @override
  Future<QuickDiagnosisResult> quickDiagnosis({
    required String brand,
    required String model,
    String? engineCode,
    int? year,
    int? mileageKm,
    required String userDescription,
  }) async {
    calls++;
    return const QuickDiagnosisResult(
      status: 'completed',
      llmDiagnosis: 'Olası enjektör sorunu',
      probableCauses: ['Enjektör sızdırması'],
      urgencyLevel: 'medium',
      confidence: 'low',
    );
  }
}

Future<ProviderContainer> _pump(WidgetTester tester, _FakeApi api) async {
  final container = ProviderContainer(overrides: [apiClientProvider.overrideWithValue(api)]);
  final router = GoRouter(routes: [
    GoRoute(path: '/', builder: (_, __) => const QuickDiagnosisScreen()),
    GoRoute(path: '/register', builder: (_, __) => const Scaffold(body: Text('KAYIT'))),
  ]);
  await tester.pumpWidget(UncontrolledProviderScope(
    container: container,
    child: MaterialApp.router(routerConfig: router, theme: AppTheme.dark),
  ));
  await tester.pump();
  return container;
}

Future<void> _fillVehicle(WidgetTester tester) async {
  await tester.enterText(find.byType(TextField).at(0), 'Renault');
  await tester.pump();
  await tester.enterText(find.byType(TextField).at(1), 'Clio');
  await tester.pump();
}

void main() {
  setUpAll(() => GoogleFonts.config.allowRuntimeFetching = false);

  testWidgets('kisa belirtiyle istek atilmaz', (tester) async {
    final api = _FakeApi();
    await _pump(tester, api);
    await _fillVehicle(tester);
    await tester.enterText(find.widgetWithText(TextField, 'Belirti'), 'kısa');
    await tester.ensureVisible(find.text('Teşhis al'));
    await tester.tap(find.text('Teşhis al'));
    await tester.pump(const Duration(seconds: 1));

    expect(api.calls, 0);
    expect(find.textContaining('detaylı tarif'), findsOneWidget);
    await tester.pumpAndSettle();
  });

  testWidgets('sonuc ve garaj daveti; davet taslagi birakip kayda gider', (tester) async {
    final api = _FakeApi();
    final container = await _pump(tester, api);
    await _fillVehicle(tester);
    await tester.enterText(
      find.widgetWithText(TextField, 'Belirti'),
      'Soğuk çalıştırmada motor tekliyor',
    );
    await tester.ensureVisible(find.text('Teşhis al'));
    await tester.tap(find.text('Teşhis al'));
    await tester.pump(const Duration(seconds: 1));

    expect(api.calls, 1);
    expect(find.text('Olası enjektör sorunu'), findsOneWidget);
    expect(find.text('Bu aracı garajına ekle'), findsOneWidget);

    await tester.ensureVisible(find.text('Ücretsiz hesap aç'));
    await tester.tap(find.text('Ücretsiz hesap aç'));
    await tester.pumpAndSettle();

    final draft = container.read(vehicleDraftProvider);
    expect(draft?.brand, 'Renault');
    expect(draft?.model, 'Clio');
    expect(find.text('KAYIT'), findsOneWidget);
  });
}
