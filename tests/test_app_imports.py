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
