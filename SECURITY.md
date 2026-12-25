# Güvenlik politikası

## Açık bildirme

Bir güvenlik açığı bulduysanız lütfen **herkese açık bir issue açmayın**.
GitHub'ın özel bildirim kanalını kullanın:
[Security advisories → Report a vulnerability](https://github.com/ibrahimtariksolak/Otorika/security/advisories/new).

Bildirime şunları ekleyin:

- etkilenen uç nokta ya da dosya,
- yeniden üretme adımları,
- olası etki (ör. başka bir kullanıcının aracına erişim, kişisel veri sızıntısı).

İlk yanıtı birkaç gün içinde vermeye çalışıyoruz. Açık düzeltilene kadar
ayrıntıları paylaşmamanızı rica ederiz.

## Kapsam

Öncelikli konular:

- Kimlik doğrulama ve yetki: durum değiştiren her uç ya `get_current_user`
  ister ya da `PUBLIC_WRITE_ROUTES` listesinde açıkça yer alır (test:
  `tests/test_app_imports.py`). Bu kuralı atlatan her yol açıktır.
- Kişisel veri: kullanıcı metinlerinde maskeleme (`seed/redact.py`),
  KVKK kapsamındaki alanlar.
- Gizli anahtarların depoya sızması.

## Gizli anahtarlar

`.env` dosyası `.gitignore`'dadır ve asla commit edilmemelidir. Örnek değerler
`.env.example` dosyasında. Üretimde `JWT_SECRET` mutlaka değiştirilmelidir;
varsayılan değer (`CHANGE_ME_IN_PRODUCTION`) güvensizdir.
