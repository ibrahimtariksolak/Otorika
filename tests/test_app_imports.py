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


def test_app_starts_and_registers_expected_routes():
    """
    Uygulama ayağa kalkmalı ve yeni uç noktalar kayıtlı olmalı.

    Rota listesini kontrol etmek, bir router'ı main.py'ye eklemeyi unutma
    hatasını da yakalar -- kod doğru ama erişilemez olduğunda test yeşil
    kalmamalı.
    """
    from app.main import app

    registered = {
        (path, method)
        for route in app.routes
        if hasattr(route, "methods")
        for path in [route.path]
        for method in route.methods
    }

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
}


def _requires_auth(route) -> bool:
    """Rotanin bagimlilik agacinda `get_current_user` var mi?"""
    from app.api.deps import get_current_user

    seen, stack = set(), [route.dependant]
    while stack:
        dependant = stack.pop()
        for sub in dependant.dependencies:
            if sub.call is get_current_user:
                return True
            if id(sub) not in seen:
                seen.add(id(sub))
                stack.append(sub)
    return False


def test_all_write_endpoints_require_authentication():
    """
    Durum değiştiren her uç ya kimlik doğrulaması istemeli ya da açıkça
    "herkese açık" diye listelenmiş olmalı.

    Sessizce korumasız kalan bir yazma ucu, veritabanına sınırsız kayıt
    yazılmasına izin verir.
    """
    from app.main import app

    write_methods = {"POST", "PUT", "PATCH", "DELETE"}
    unguarded = sorted(
        (route.path, method)
        for route in app.routes
        if hasattr(route, "methods") and route.path.startswith("/api/v1")
        for method in route.methods & write_methods
        if (route.path, method) not in PUBLIC_WRITE_ROUTES
        and not _requires_auth(route)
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
    from app.main import app

    registered = {
        (route.path, method)
        for route in app.routes
        if hasattr(route, "methods")
        for method in route.methods
    }
    stale = sorted(PUBLIC_WRITE_ROUTES - registered)
    assert not stale, f"artık var olmayan uçlar izin listesinde: {stale}"
