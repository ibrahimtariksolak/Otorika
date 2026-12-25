// Otorika mobil - temel duman testi (smoke test).
//
// Bu, `flutter create .` ile gelen varsayilan sayac uygulamasi testinin
// yerine gecti -- bizim kok widget'imiz `OtorikaApp` (bkz. lib/main.dart),
// varsayilan sablondaki `MyApp` degil.
//
// Kapsam bilincli olarak dar tutuldu: uygulamanin cokmeden ayaga kalkip
// splash ekranini gosterdigini dogrular. Auth/API akislarini test etmek
// icin ApiClient'in mock'lanmasi gerekir -- bu, bir sonraki artimda
// eklenebilecek bir gelistirme.

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:google_fonts/google_fonts.dart';

import 'package:otorika_mobile/main.dart';

void main() {
  // google_fonts testte fontu agdan indirmeye calisiyor; indirme bir Timer
  // birakiyor ve test "widget agaci kapandi ama Timer bekliyor" diye
  // dusuyordu. Font testin konusu degil.
  setUpAll(() => GoogleFonts.config.allowRuntimeFetching = false);

  testWidgets('Uygulama cokmeden acilir ve splash ekranini gosterir', (tester) async {
    await tester.pumpWidget(const ProviderScope(child: OtorikaApp()));

    // Ilk frame: auth durumu henuz cozulmedigi icin splash ekranindayiz.
    await tester.pump();

    // Logo artik metin degil, CustomPainter ile cizilen wordmark
    // (shared/widgets/otorika_logo.dart); ekran okuyucu etiketiyle bulunur.
    expect(find.bySemanticsLabel('Otorika'), findsOneWidget);

    // Splash'teki flutter_animate gecikmeleri (delay: 150/300 ms) Timer
    // kuruyor; zamani ilerletmeden test biterse "Timer bekliyor" diye duser.
    await tester.pump(const Duration(seconds: 1));
  });
}
