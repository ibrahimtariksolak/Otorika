"""
Elle giriş doğrulayıcısı testleri -- veritabanı gerektirmez.

Bu doğrulayıcının işi, iki riski YAPISAL olarak engellemek:

  1. Hukuki: tek bir kaynaktan sistematik kopyalama. Tek tek olgular
     serbest olsa bile bir veritabanının önemli kısmını almak ayrıca
     ihlaldir (FSEK Ek m.8). "En az iki bağımsız kaynak" şartı bunu
     hatırlamaya değil, kurala bağlar.
  2. Sorumluluk: kanıtı aşan güven iddiası. İki forum gönderisi 'high'
     olamaz -- yanlış çıkarsa iddia bizim olur.

Kural hatırlanmak zorunda kalırsa, er ya da geç unutulur.
"""
import json
from datetime import date

import pytest

from seed.manual_records import (
    ManualRecord,
    Source,
    SourceKind,
    ValidationError,
    load_records,
    parse_record,
    source_note_for,
    validate,
)

_TODAY = date(2026, 8, 5)

_SYMPTOM = (
    "Soğuk çalıştırmada zor ateşleme, rölantide düzensiz çalışma ve "
    "motor uyarı lambasının aralıklı yanması."
)
_CAUSE = (
    "Enjektör geri dönüş hortumlarının conta yüzeylerinde zamanla "
    "sertleşme oluşuyor."
)


def _record(sources: list[Source], confidence: str = "low", **kwargs) -> ManualRecord:
    defaults = dict(
        brand="Renault",
        model="Megane",
        engine_code="1.5 dCi",
        title="Enjektör geri dönüş hattında kaçak",
        symptom=_SYMPTOM,
        probable_cause=_CAUSE,
        sources=sources,
        confidence=confidence,
    )
    defaults.update(kwargs)
    return ManualRecord(**defaults)


def _src(kind: SourceKind, reference: str = "Kaynak A") -> Source:
    return Source(kind=kind, reference=reference, accessed=_TODAY)


# --------------------------------------------------------------------------
# Kaynak sayısı ve bağımsızlığı
# --------------------------------------------------------------------------


def test_record_without_sources_is_rejected():
    result = validate(_record([]))
    assert not result.ok
    assert any("Kaynak yok" in e for e in result.errors)


def test_single_social_source_is_rejected():
    """
    Tek forum gönderisi kronik arıza değildir; ayrıca tek kaynaktan
    çekmek veritabanı hakkı açısından da riskli olandır.
    """
    result = validate(_record([_src(SourceKind.SOCIAL)]))
    assert not result.ok
    assert any("iki bağımsız kaynak" in e for e in result.errors)


def test_single_official_source_is_enough():
    """
    Yargı kararı bilirkişi tespitine dayanır ve dosya numarasıyla
    doğrulanabilir -- tek başına yeterlidir.
    """
    result = validate(
        _record([_src(SourceKind.OFFICIAL, "Yargıtay E.2019/1234")], confidence="high")
    )
    assert result.ok, result.errors


def test_duplicate_reference_is_not_two_sources():
    """Aynı kaynağı iki kez yazmak iki bağımsız kaynak değildir."""
    result = validate(
        _record([_src(SourceKind.SOCIAL, "Forum X"), _src(SourceKind.TECHNICAL, "forum x")])
    )
    assert not result.ok
    assert any("BAĞIMSIZ" in e for e in result.errors)


# --------------------------------------------------------------------------
# Güven seviyesi kanıtla tutarlı mı
# --------------------------------------------------------------------------


def test_high_confidence_requires_official_or_manufacturer():
    """Forum sayısını artırmak 'high' güven üretmez -- sayı kaliteyi ikame etmez."""
    many_forums = [_src(SourceKind.SOCIAL, f"Forum {i}") for i in range(5)]
    result = validate(_record(many_forums, confidence="high"))
    assert not result.ok
    assert any("sayı, kaliteyi ikame etmez" in e for e in result.errors)


def test_medium_confidence_requires_more_than_user_reports():
    result = validate(
        _record(
            [_src(SourceKind.SOCIAL, "Forum A"), _src(SourceKind.SOCIAL, "Forum B")],
            confidence="medium",
        )
    )
    assert not result.ok


def test_two_sources_with_technical_allows_medium():
    result = validate(
        _record(
            [_src(SourceKind.TECHNICAL, "Teknik inceleme"), _src(SourceKind.SOCIAL, "Forum")],
            confidence="medium",
        )
    )
    assert result.ok, result.errors


def test_invalid_confidence_value_is_rejected():
    result = validate(_record([_src(SourceKind.OFFICIAL)], confidence="çok_yüksek"))
    assert not result.ok


# --------------------------------------------------------------------------
# İçerik yeterliliği
# --------------------------------------------------------------------------


def test_too_short_symptom_is_rejected():
    """
    Belirti, kullanıcının kendi aracında tanıyabileceği kadar somut
    olmalı. "Ses yapıyor" bir teşhis girdisi değildir.
    """
    result = validate(_record([_src(SourceKind.OFFICIAL)], symptom="Ses yapıyor."))
    assert not result.ok
    assert any("Belirti çok kısa" in e for e in result.errors)


def test_cost_range_must_be_ordered():
    result = validate(
        _record(
            [_src(SourceKind.OFFICIAL)],
            estimated_cost_min_try=50_000,
            estimated_cost_max_try=10_000,
        )
    )
    assert not result.ok


def test_year_range_must_be_ordered():
    result = validate(_record([_src(SourceKind.OFFICIAL)], year_from=2020, year_to=2015))
    assert not result.ok


# --------------------------------------------------------------------------
# Uyarılar (yüklemeyi engellemez ama görünür)
# --------------------------------------------------------------------------


def test_missing_engine_code_warns():
    result = validate(_record([_src(SourceKind.OFFICIAL)], engine_code=None))
    assert result.ok
    assert any("Motor kodu boş" in w for w in result.warnings)


def test_only_social_sources_warn():
    result = validate(
        _record([_src(SourceKind.SOCIAL, "Forum A"), _src(SourceKind.SOCIAL, "Forum B")])
    )
    assert result.ok
    assert any("kullanıcı beyanı" in w for w in result.warnings)


# --------------------------------------------------------------------------
# Atıf metni
# --------------------------------------------------------------------------


def test_source_note_records_what_not_what_it_said():
    """
    `source_note` kaynağın NE OLDUĞUNU yazar. Bu hem kullanıcıya
    şeffaflık sağlar hem itiraz geldiğinde bağımsız araştırma yapıldığının
    kaydıdır.
    """
    note = source_note_for(
        _record([_src(SourceKind.OFFICIAL, "Yargıtay E.2019/1234"), _src(SourceKind.SOCIAL, "Forum")])
    )
    assert "Bağımsız araştırma" in note
    assert "Yargıtay E.2019/1234" in note
    assert "2026-08-05" in note


# --------------------------------------------------------------------------
# Dosya okuma
# --------------------------------------------------------------------------


def test_missing_required_field_raises():
    with pytest.raises(ValidationError, match="Zorunlu alanlar eksik"):
        parse_record({"brand": "Renault", "model": "Megane"})


def test_invalid_source_kind_raises():
    with pytest.raises(ValidationError, match="geçersiz ya da eksik 'kind'"):
        parse_record(
            {
                "brand": "Renault", "model": "Megane", "title": "X",
                "symptom": _SYMPTOM, "probable_cause": _CAUSE,
                "sources": [{"kind": "guvenilir_arkadasim", "reference": "A",
                             "accessed": "2026-08-05"}],
            }
        )


def test_template_files_are_skipped(tmp_path):
    """
    Alt çizgiyle başlayan dosyalar şablondur. Şablondaki uydurma
    kayıtların veritabanına sızması, gerçek veriden ayırt edilemeyeceği
    için en kötü sonuç olurdu.
    """
    (tmp_path / "_ORNEK.json").write_text(
        json.dumps([{"brand": "Uydurma", "model": "X", "title": "Y",
                     "symptom": _SYMPTOM, "probable_cause": _CAUSE, "sources": []}]),
        encoding="utf-8",
    )
    (tmp_path / "gercek.json").write_text(
        json.dumps([{
            "brand": "Renault", "model": "Megane", "title": "Gerçek kayıt",
            "symptom": _SYMPTOM, "probable_cause": _CAUSE,
            "sources": [{"kind": "official", "reference": "Yargıtay E.2019/1",
                         "accessed": "2026-08-05"}],
            "confidence": "high",
        }]),
        encoding="utf-8",
    )

    results = load_records(tmp_path)
    assert len(results) == 1
    assert results[0][0].brand == "Renault"


def test_shipped_template_is_not_loadable_as_data():
    """Repodaki _ORNEK.json gerçek veri olarak yüklenmemeli."""
    from seed.manual_records import MANUAL_DIR

    assert (MANUAL_DIR / "_ORNEK.json").exists(), "şablon dosyası bulunmalı"
    assert load_records(MANUAL_DIR) == []
