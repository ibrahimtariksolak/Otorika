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


# --------------------------------------------------------------------------
# --prune: seed'de artık bulunmayan editoryal kayıtları temizler
# --------------------------------------------------------------------------
#
# Somut olay: Tofaş Şahin/Doğan/Kartal kayıtlarına "1.6 E-torQ" ve "1.4 Fire"
# motorları yazılmıştı -- bu motorlar o araçlarda hiç kullanılmadı. Seed
# düzeltildi, ama tekilleştirme anahtarı motor kodunu içerdiği için yeni
# kayıt EKLENDİ ve yanlış olan yerinde kaldı. Kullanıcı aynı araç için biri
# uydurma iki kayıt görüyordu.


def _editorial(engine_code, title="Yağ içi triger kayışının çözünmesi",
               brand="Tofaş", model="Şahin"):
    return _entry(engine_code, title=title, brand=brand, model=model,
                  source_type="editorial")


def test_prune_removes_records_missing_from_seed(db_session, run_load):
    """Motor kodu düzeltilince ESKİ kayıt veritabanında kalmamalı."""
    run_load([_editorial("1.6 E-torQ")])
    assert _count(db_session, brand="Tofaş") == 1

    # Seed düzeltildi: doğru motor "1.6 i.e."
    run_load([_editorial("1.6 i.e.")], prune=True)

    engines = {
        issue.engine_code
        for issue in db_session.execute(
            select(ChronicIssue).where(ChronicIssue.brand == "Tofaş")
        ).scalars()
    }
    assert engines == {"1.6 i.e."}, f"uydurma motor kaydı kaldı: {engines}"


def test_prune_leaves_other_sources_alone(db_session, run_load):
    """
    NHTSA kayıtları seed dosyasında olmasa bile silinmemeli.

    O dosya artımlı üretiliyor; eksik olması kaydın geçersiz olduğu anlamına
    gelmez. Otomatik kaynakları temizlemek --replace-source'un işi.
    """
    run_load([_entry("1.8")])  # source_type="nhtsa"
    assert _count(db_session, brand="Toyota") == 1

    run_load([_editorial("1.6 i.e.")], prune=True)

    assert _count(db_session, brand="Toyota") == 1, (
        "prune yalnızca editoryal kayıtlara dokunmalı."
    )


def test_prune_keeps_records_still_present(db_session, run_load):
    """Seed'de duran kayıt silinmemeli -- prune bir 'hepsini sil' değil."""
    run_load([_editorial("1.6 i.e."), _editorial("1.4", model="Doğan")])
    run_load([_editorial("1.6 i.e."), _editorial("1.4", model="Doğan")], prune=True)
    assert _count(db_session, brand="Tofaş") == 2


def test_prune_dry_run_deletes_nothing(db_session, run_load):
    """--dry-run ile ne silineceği görülür ama silinmez."""
    run_load([_editorial("1.6 E-torQ")])
    run_load([_editorial("1.6 i.e.")], prune=True, dry_run=True)
    assert _count(db_session, brand="Tofaş") == 1, "dry-run veri silmemeli"


def test_prune_refuses_with_only(db_session, run_load):
    """
    --only ile birlikte çalışmayı REDDETMELİ.

    Tek dosya okunduğunda diğer dosyaların editoryal kayıtları "istenen"
    kümesine giremez ve TAMAMI silinirdi. Sessiz veri kaybı yerine hata.
    """
    run_load([_editorial("1.6 i.e.")])
    with pytest.raises(SystemExit, match="--prune"):
        run_load(
            [_editorial("1.6 i.e.")],
            prune=True,
            only="chronic_issues_test.json",
        )
    assert _count(db_session, brand="Tofaş") == 1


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
