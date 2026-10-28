"""
Modül import duman testi -- veritabanı gerektirmez.

NEDEN GEREKLİ: `ruff.toml` içinde F821 (tanımsız isim) bilerek kapalı,
çünkü SQLAlchemy'nin string tip açıklamalarında yanlış pozitif üretiyor.
Bunun bedeli, gerçek bir eksik import'un lint'ten geçmesi: bir uç noktaya
`Response` dönüş tipi eklenip import unutulduğunda ruff sessiz kaldı ve
hata ancak uygulama ayağa kalkarken ortaya çıktı.

Bu test her modülü gerçekten import ederek o boşluğu kapatır: eksik import,
yazım hatası ya da döngüsel bağımlılık burada patlar.
"""
import importlib
import pkgutil

import pytest

import app as app_package


def _module_names() -> list[str]:
    return [
        name
        for _finder, name, _ispkg in pkgutil.walk_packages(
            app_package.__path__, prefix="app."
        )
    ]


@pytest.mark.parametrize("module_name", _module_names())
def test_module_imports(module_name):
    importlib.import_module(module_name)


# --------------------------------------------------------------------------
# Rota listesi OpenAPI'den okunur, app.routes'tan DEGIL
# --------------------------------------------------------------------------
#
# Onceden `app.routes` duz bir liste gibi geziliyordu. FastAPI 0.139 bunu
# degistirdi: `include_router` artik rotalari app.routes icine
# DUZLESTIRMIYOR, her include icin bir `_IncludedRouter` nesnesi ekliyor ve
# gercek uclar onun altinda yasiyor. Sonucta 11 router'in tamami
# `hasattr(route, "methods")` suzgecinden dusuyor ve app.routes yalnizca 16
# giris donduruyor (4 varsayilan + 11 sarmalayici + /health).
#
# Bu, iki katmanli bir hataydi:
#   * Beklenen uclari arayan test kirmiziya dondu -- iyi, gorunur hata.
#   * Ama "korumasiz yazma ucu var mi?" testi BOS KUMEDE gezip YESIL kaldi.
#     Sessizce hicbir sey dogrulamayan bir guvenlik testi, olmayan bir
#     testten daha kotudur: var sanilir.
#
# Artik `app.openapi()` kullaniliyor. Bu hem KAMUSAL ve kararli bir API,
# hem de dogru soruyu soruyor: istemcinin gordugu sozlesmede bu uc ne
# vadediyor? Kimlik dogrulamasi da orada `security` alaniyla duruyor
# (get_current_user bir HTTPBearer semasina bagli oldugu icin FastAPI onu
# semaya kendisi yaziyor).

_WRITE_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})


def _operations() -> dict[tuple[str, str], dict]:
    """(yol, METOT) -> OpenAPI operasyon nesnesi."""
    from app.main import app

    return {
        (path, method.upper()): operation
        for path, operations in app.openapi()["paths"].items()
        for method, operation in operations.items()
    }


def _write_operations() -> dict[tuple[str, str], dict]:
    return {k: v for k, v in _operations().items() if k[1] in _WRITE_METHODS}


def test_app_starts_and_registers_expected_routes():
    """
    Uygulama ayağa kalkmalı ve yeni uç noktalar kayıtlı olmalı.

    Rota listesini kontrol etmek, bir router'ı main.py'ye eklemeyi unutma
    hatasını da yakalar -- kod doğru ama erişilemez olduğunda test yeşil
    kalmamalı.
    """
    registered = set(_operations())

    expected = [
        ("/api/v1/vehicles/{vehicle_id}", "PATCH"),
        ("/api/v1/vehicles/{vehicle_id}", "DELETE"),
        ("/api/v1/vehicles/{vehicle_id}/maintenance/{record_id}", "PATCH"),
        ("/api/v1/diagnosis", "DELETE"),
        ("/api/v1/diagnosis/{diagnosis_id}", "DELETE"),
        ("/api/v1/report-queries", "DELETE"),
    ]
    missing = [item for item in expected if item not in registered]
    assert not missing, f"kayıtlı olmayan uç noktalar: {missing}"


# --------------------------------------------------------------------------
# Yazma uclari kimlik dogrulamasi istemeli
# --------------------------------------------------------------------------
#
# Bu test, kaldirilan degerleme modulunden ders alinarak yazildi. O modulun
# iki ucu da (`POST /valuation/listings`, `POST /valuation/listings/{id}/
# report`) yalnizca `get_db` aliyordu -- projedeki diger TUM yazma uclari
# `get_current_user` kullanirken. Router main.py'de kayitli oldugu icin
# uclar canliydi ve herkes sinirsiz kayit yazabiliyordu.
#
# Hicbir test bunu yakalamadi, cunku her uc tek tek sinaniyordu; kimse
# "hangi yazma ucu korumasiz?" diye toplu soru sormamisti. Asagidaki test
# tam da o soruyu soruyor, dolayisiyla ayni hatanin BASKA bir modulde
# tekrarlanmasini da yakalar.

#: Bilerek herkese acik yazma uclari. Yeni bir giris eklemek, o ucun
#: kimlik dogrulamasiz olmasinin BILINCLI bir karar oldugunu belgeler.
PUBLIC_WRITE_ROUTES = {
    ("/api/v1/auth/register", "POST"),  # hesap acmak icin oturum gerekemez
    ("/api/v1/auth/login", "POST"),     # oturumu bu uc uretiyor
    # POST ama DURUM DEGISTIRMIYOR: teshis uretip kaydetmeden dondurur.
    # Maliyet korumasi IP + toplam saatlik sinirda (rate_limit.py).
    ("/api/v1/diagnosis/quick", "POST"),
}


def test_write_endpoint_scan_is_not_vacuous():
    """
    ÖNCE tarama yönteminin kendisi doğrulanır.

    Bu test, aşağıdaki güvenlik kontrolünün bir kez SESSİZCE devre dışı
    kalmış olmasından doğdu: FastAPI 0.139 rota listesinin yapısını
    değiştirince tarama sıfır uç görmeye başladı ve "korumasız uç yok"
    diyerek yeşil kaldı. Boş kümede gezen bir kontrol, hiç olmayan bir
    kontrolden daha tehlikelidir -- çünkü var sanılır.

    Sayı kasıtlı olarak gevşek: amaç uç saymak değil, taramanın çalıştığını
    kanıtlamak.
    """
    found = _write_operations()
    assert len(found) >= 15, (
        f"yalnızca {len(found)} yazma ucu görüldü -- tarama bozulmuş olmalı. "
        "Aşağıdaki kimlik doğrulama kontrolü bu listeye dayanıyor."
    )
    assert all(path.startswith("/api/v1") for path, _ in found)


def test_all_write_endpoints_require_authentication():
    """
    Durum değiştiren her uç ya kimlik doğrulaması istemeli ya da açıkça
    "herkese açık" diye listelenmiş olmalı.

    Sessizce korumasız kalan bir yazma ucu, veritabanına sınırsız kayıt
    yazılmasına izin verir.
    """
    unguarded = sorted(
        key
        for key, operation in _write_operations().items()
        if key not in PUBLIC_WRITE_ROUTES and not operation.get("security")
    )
    assert not unguarded, (
        "kimlik doğrulaması istemeyen yazma uçları: "
        f"{unguarded}\nBilinçli bir kararsa PUBLIC_WRITE_ROUTES'a ekleyin."
    )


def test_public_write_route_allowlist_is_not_stale():
    """
    İzin listesindeki her giriş gerçekten var olmalı.

    Kaldırılmış bir ucun listede kalması, ileride aynı yolu kullanan yeni
    bir ucun sessizce muaf olmasına yol açar.
    """
    stale = sorted(PUBLIC_WRITE_ROUTES - set(_operations()))
    assert not stale, f"artık var olmayan uçlar izin listesinde: {stale}"
