"""
Seed yükleyici testleri -- veritabanı gerektirir.

En kritik olanı `test_engine_variants_are_not_collapsed`. Gerçek bir
çalıştırmada 9.252 NHTSA grubundan ~1.700'ü sessizce kayboldu: tekilleştirme
anahtarı motor kodunu içermediği için "Corolla 1.8 / Motor" ile "Corolla LE
/ Motor" aynı kayıt sayıldı. Sayaç bunları "zaten mevcuttu" diye raporladığı
için hata görünmez kaldı -- en tehlikeli hata türü.
"""
import json

import pytest
from sqlalchemy import select

from app.models.chronic_issue import ChronicIssue, ChronicIssueSourceType

_SYMPTOM = "Soğukta motordan tıkırtı geliyor ve rölanti düzensizleşiyor."
_CAUSE = "Zincir gerdirici baskı yapmıyor."


def _entry(engine_code, title="Motor ile ilgili tekrarlayan arıza bildirimi",
           brand="Toyota", model="Corolla", source_type="nhtsa"):
    return {
        "brand": brand,
        "model": model,
        "engine_code": engine_code,
        "year_from": 2015,
        "year_to": 2020,
        "title": title,
        "symptom": _SYMPTOM,
        "probable_cause": _CAUSE,
        "source_type": source_type,
        "source_note": "Test",
        "confidence": "medium",
        "verification_count": 5,
    }


@pytest.fixture()
def run_load(db_session, tmp_path, monkeypatch):
    """`seed.load_seed.load`'u test oturumuna bağlar."""
    import seed.load_seed as load_seed

    class _SessionProxy:
        def __call__(self):
            return self

        def __getattr__(self, name):
            return getattr(db_session, name)

    monkeypatch.setattr(load_seed, "SessionLocal", lambda: _SessionProxy())
    monkeypatch.setattr(load_seed, "SEED_DIR", tmp_path)
    # Test transaction'ı sonda rollback edilecek; commit'i no-op yap.
    monkeypatch.setattr(db_session, "commit", db_session.flush)
    monkeypatch.setattr(db_session, "close", lambda: None)

    def _run(entries, **kwargs):
        (tmp_path / "chronic_issues_test.json").write_text(
            json.dumps(entries, ensure_ascii=False), encoding="utf-8"
        )
        load_seed.load(**kwargs)

    return _run


def _count(db_session, **filters) -> int:
    stmt = select(ChronicIssue)
    for key, value in filters.items():
        stmt = stmt.where(getattr(ChronicIssue, key) == value)
    return len(db_session.execute(stmt).scalars().all())


def test_engine_variants_are_not_collapsed(db_session, run_load):
    """
    Aynı marka+model+başlık ama FARKLI motor kodu = farklı araç.

    Motor kodu tekilleştirme anahtarında yoksa ikincisi sessizce düşer.
    Gerçek veride bu ~1.700 kayıt kaybına yol açtı.
    """
    run_load([_entry("1.8"), _entry("LE"), _entry("2.0 D-4D")])

    assert _count(db_session, brand="Toyota", model="Corolla") == 3, (
        "Farklı motor varyantları ayrı kayıt olarak girmeli."
    )
    engines = {
        issue.engine_code
        for issue in db_session.execute(
            select(ChronicIssue).where(ChronicIssue.model == "Corolla")
        ).scalars()
    }
    assert engines == {"1.8", "LE", "2.0 D-4D"}


def test_true_duplicates_are_still_skipped(db_session, run_load):
    """Gerçek tekrar (aynı motor dahil) yine de bir kez girmeli."""
    run_load([_entry("1.8"), _entry("1.8")])
    assert _count(db_session, brand="Toyota", model="Corolla") == 1


def test_rerun_is_idempotent(db_session, run_load):
    run_load([_entry("1.8"), _entry("LE")])
    run_load([_entry("1.8"), _entry("LE")])
    assert _count(db_session, brand="Toyota", model="Corolla") == 2


def test_null_engine_code_is_distinct_from_named(db_session, run_load):
    """Motor kodu belirtilmemiş kayıt, belirtilmişten ayrı bir kayıttır."""
    run_load([_entry(None), _entry("1.8")])
    assert _count(db_session, brand="Toyota", model="Corolla") == 2


def test_replace_source_clears_only_that_source(db_session, run_load):
    run_load([_entry("1.8"), _entry("2.0", source_type="editorial")])
    assert _count(db_session, model="Corolla") == 2

    run_load([_entry("1.8")], replace_source="nhtsa")

    assert _count(db_session, source_type=ChronicIssueSourceType.NHTSA) == 1
    assert _count(db_session, source_type=ChronicIssueSourceType.EDITORIAL) == 1, (
        "--replace-source nhtsa, editoryal kayıtlara dokunmamalı."
    )


def test_replace_source_rejects_typo_with_helpful_message(run_load):
    """
    Bu bayrak VERİ SİLER. Yazım hatasında ham ValueError traceback'i yerine
    ne yazılması gerektiğini söyleyen bir mesaj çıkmalı.
    """
    with pytest.raises(SystemExit, match="geçerli bir kaynak tipi değil"):
        run_load([_entry("1.8")], replace_source="nhtsam")


@pytest.mark.parametrize("protected", ["editorial", "community", "official"])
def test_replace_source_refuses_manual_sources(run_load, protected):
    """
    Elle üretilen kaynaklar yeniden oluşturulamaz; silinmesi kalıcı veri
    kaybıdır. Yükleyici bunu reddetmeli, uyarıp devam etmemeli.
    """
    with pytest.raises(SystemExit, match="elle üretilir"):
        run_load([_entry("1.8")], replace_source=protected)
