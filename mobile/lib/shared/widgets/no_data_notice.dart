import 'package:flutter/material.dart';

import '../../core/theme/app_theme.dart';

/// "Kayit bulunamadi" durumunun DURUST aciklamasi.
///
/// Tek bir bilesende toplanmasinin sebebi: bu mesaj urunun en kritik
/// cumlesi ve her ekranda AYNI olmak zorunda. Ayri ayri yazilsaydi biri
/// guncellenip digeri unutulur, bir ekranda "kayit yok" deyip birakan
/// baska bir ekran kalirdi.
///
/// Neden bu kadar onemli: veritabanimizda kayit olmamasi, aracin sorunsuz
/// oldugu anlamina GELMEZ -- yalnizca elimizde yeterli veri olmadigini
/// gosterir. Kullanici bos sonucu "temiz arac" diye okursa, urun ona
/// yanlis bir guven vermis olur. Bu, sahip olmadigimiz bir bilgiyi varmis
/// gibi sunmanin en sinsi hali.
class NoDataNotice extends StatelessWidget {
  /// Ekrana ozel ilk cumle.
  final String headline;

  const NoDataNotice({
    super.key,
    this.headline =
        'Bu araç için veritabanımızda kayıtlı kronik arıza bulunamadı.',
  });

  @override
  Widget build(BuildContext context) {
    final colors = context.appColors;
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: colors.surfaceMuted,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: colors.border),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(Icons.info_outline_rounded, size: 17, color: colors.accent),
          const SizedBox(width: 10),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  headline,
                  style: TextStyle(
                    fontSize: 13,
                    height: 1.45,
                    color: colors.foregroundMuted,
                  ),
                ),
                const SizedBox(height: 8),
                RichText(
                  text: TextSpan(
                    style: TextStyle(
                      fontSize: 13,
                      height: 1.45,
                      color: colors.foregroundMuted,
                    ),
                    children: [
                      TextSpan(
                        text: 'Bu, aracın sorunsuz olduğu anlamına gelmez. ',
                        style: TextStyle(
                          fontWeight: FontWeight.w700,
                          color: Theme.of(context).colorScheme.onSurface,
                        ),
                      ),
                      const TextSpan(
                        text:
                            'Yalnızca elimizde yeterli veri olmadığını gösterir. '
                            'Veritabanımız hâlâ büyüyor ve özellikle Türkiye '
                            'pazarına özgü modellerde eksik. Karar vermeden '
                            'önce yetkili serviste ekspertiz yaptırın.',
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
