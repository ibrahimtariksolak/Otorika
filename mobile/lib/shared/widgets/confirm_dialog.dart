import 'package:flutter/material.dart';

import '../../core/theme/app_theme.dart';

/// Geri alinamaz islemler icin onay penceresi.
///
/// Web'deki ConfirmDialog'un (frontend/src/components/ConfirmDialog.tsx)
/// mobil karsiligi. Tek noktada durmasi bilincli: silme onaylari uygulamanin
/// dort ayri yerinde geciyor ve her birinde ayri bir AlertDialog yazilsaydi
/// metin tonu, buton sirasi ve yikici renk zamanla birbirinden ayrisirdi --
/// nitekim bakim ekraninda satir ici bir kopya zaten olusmustu.
///
/// Iki tasarim karari:
///   * Onaylama butonu SAGDA ve yikici islemde kirmizi; vazgec her zaman
///     solda ve notr. Kullanici kas hafizasiyla ayni yere basar.
///   * [description] SOMUT olmali ("12 kayit silinecek"), "emin misiniz?"
///     gibi bos bir soru degil. Kullanici neyi kaybedecegini bilmeli.
Future<bool> confirmAction(
  BuildContext context, {
  required String title,
  required String description,
  String confirmLabel = 'Onayla',
  String cancelLabel = 'Vazgeç',
  bool destructive = false,
}) async {
  final result = await showDialog<bool>(
    context: context,
    builder: (context) {
      final colors = context.appColors;
      return AlertDialog(
        title: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            if (destructive) ...[
              Icon(Icons.warning_amber_rounded, color: colors.danger, size: 22),
              const SizedBox(width: 10),
            ],
            Expanded(child: Text(title)),
          ],
        ),
        content: Text(description, style: const TextStyle(height: 1.45)),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(false),
            child: Text(cancelLabel),
          ),
          TextButton(
            onPressed: () => Navigator.of(context).pop(true),
            child: Text(
              confirmLabel,
              style: TextStyle(
                color: destructive ? colors.danger : null,
                fontWeight: FontWeight.w600,
              ),
            ),
          ),
        ],
      );
    },
  );
  // Diyalog disina dokunularak kapatilirsa `null` doner -- bu bir ONAY
  // DEGILDIR. Varsayilanin false olmasi, belirsizligi her zaman guvenli
  // tarafa cozer.
  return result ?? false;
}
