// OtoIQ mobil - temel duman testi (smoke test).
//
// Bu, `flutter create .` ile gelen varsayilan sayac uygulamasi testinin
// yerine gecti -- bizim kok widget'imiz `OtoIqApp` (bkz. lib/main.dart),
// varsayilan sablondaki `MyApp` degil.
//
// Kapsam bilinclu olarak dar tutuldu: uygulamanin cokmeden ayaga kalkip
// splash ekranini gosterdigini dogrular. Auth/API akislarini test etmek
// icin ApiClient'in mock'lanmasi gerekir -- bu, bir sonraki artimda
// eklenebilecek bir gelistirme.

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:otoiq_mobile/main.dart';

void main() {
  testWidgets('Uygulama cokmeden acilir ve splash ekranini gosterir', (tester) async {
    await tester.pumpWidget(const ProviderScope(child: OtoIqApp()));

    // Ilk frame: auth durumu henuz cozulmedigi icin splash ekranindayiz.
    await tester.pump();

    expect(find.text('OtoIQ'), findsOneWidget);
  });
}
cd