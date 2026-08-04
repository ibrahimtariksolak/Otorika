"""
OBD-II arıza kodu çözümleme testleri.

Bu servisin tamamı deterministik olduğu için veritabanı gerektirmeyen
saf birim testleriyle kapsanabiliyor -- LLM'e bağlansaydı bu mümkün
olmayacaktı.
"""
import pytest

from app.services.dtc_service import lookup, normalize_code, search_query_for


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("P0299", "P0299"),
        ("p0299", "P0299"),
        ("p 0299", "P0299"),
        ("P-0299", "P0299"),
        ("  P_0299  ", "P0299"),
    ],
)
def test_normalize_accepts_common_user_input_variants(raw, expected):
    assert normalize_code(raw) == expected


@pytest.mark.parametrize("raw", ["XYZ", "P02", "P02999", "", "12345", "Z0123"])
def test_invalid_codes_return_none(raw):
    assert lookup(raw) is None


def test_known_code_returns_dictionary_entry():
    info = lookup("P0299")
    assert info is not None
    assert info.is_known is True
    assert info.title == "Turbo yetersiz basınç"
    assert info.urgency == "high"
    assert info.common_causes  # boş olmamalı


def test_unknown_code_is_resolved_structurally():
    """
    Sözlükte olmayan kod için "bilmiyorum" denmemeli -- kodun yapısı
    sistem ailesini ve alt sistemi zaten taşıyor.
    """
    info = lookup("P0999")
    assert info is not None
    assert info.is_known is False
    assert info.system == "P"
    # P09xx şanzıman alt sistemidir.
    assert info.category == "transmission"
    assert "P0999" in info.description
    # Bilinmeyen kod için neden uydurulmamalı.
    assert info.common_causes == []


def test_powertrain_codes_are_not_all_engine_category():
    """
    P ailesinin tamamı "motor" değildir; P07xx şanzıman, P01xx yakıt
    sistemidir. Bu ayrım rapordaki kategori skorunu doğru besler.
    """
    assert lookup("P0700").category == "transmission"
    assert lookup("P0730").category == "transmission"
    assert lookup("P0301").category == "engine"
    assert lookup("P0171").category == "fuel"


@pytest.mark.parametrize(
    "code,expected_system",
    [("P0300", "P"), ("B1234", "B"), ("C1000", "C"), ("U0100", "U")],
)
def test_all_system_families_are_recognized(code, expected_system):
    info = lookup(code)
    assert info is not None
    assert info.system == expected_system


def test_generic_vs_manufacturer_specific_flag():
    # İkinci hane 0 -> jenerik, 1 -> üreticiye özel.
    assert lookup("P0171").is_generic is True
    assert lookup("P1171").is_generic is False


def test_search_query_combines_title_and_causes():
    query = search_query_for(lookup("P0299"))
    assert "Turbo yetersiz basınç" in query
    assert "aktüatör" in query.lower()


def test_lookup_is_deterministic():
    results = {lookup("P0420").title for _ in range(20)}
    assert len(results) == 1


# --------------------------------------------------------------------------
# Uç nokta
# --------------------------------------------------------------------------


def test_dtc_endpoint_requires_no_auth(client):
    resp = client.get("/api/v1/dtc/P0299")
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["code"] == "P0299"
    assert body["is_known"] is True
    assert body["related_issues"] == []


def test_dtc_endpoint_rejects_invalid_code(client):
    resp = client.get("/api/v1/dtc/XYZ")
    assert resp.status_code == 422, resp.text


def test_dtc_endpoint_normalizes_lowercase(client):
    resp = client.get("/api/v1/dtc/p0420")
    assert resp.status_code == 200, resp.text
    assert resp.json()["code"] == "P0420"
