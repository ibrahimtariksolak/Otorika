"""
Muayene istatistiklerini rapora hazırlayan sorgu katmanı.

NEDEN BU DOSYA VAR

`inspection_stats` tablosu, migration'ı ve veri hattı (seed/mot_ingest.py +
seed/load_mot.py) aylardır duruyordu ama HİÇBİR KOD OKUMUYORDU. Tablo
doluyordu, kimse görmüyordu.

Bu, ürünün en büyük veri boşluğuyla doğrudan ilgili. Kronik arıza
kayıtlarının %97'si NHTSA'dan geliyor, NHTSA ise ABD pazarı: Renault,
Peugeot, Citroën, Dacia, Škoda, Seat, Opel orada satılmıyor. Yani
Türkiye'nin en çok sürdüğü arabalarda kayıt neredeyse sıfır. MOT verisi
tam da o 15 markayı kapsıyor.

NE SÖYLER, NE SÖYLEMEZ

MOT bir arıza ANLATIMI değil, bir ÖLÇÜMdür. "Şu modelde fren kaynaklı
muayeneden kalma oranı, aynı yaştaki araçların 1,8 katı" der; NEDEN'ini
söylemez. Bu yüzden kronik arıza listesine karıştırılmaz, ayrı sunulur.

Kapsamadığı şeyler de açıkça söylenmeli: DVSA'nın bileşen ağacında araçlar
için MOTOR ve ŞANZIMAN bölümü YOKTUR (bkz. seed/mot_config.py
MOT_UNCOVERED_CATEGORIES). "Bu araçta motor sorunu görünmüyor" demek,
ölçülmemiş bir şeyi ölçülmüş gibi sunmak olurdu.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import date

from sqlalchemy import select
from sqlalchemy.exc import ProgrammingError
from sqlalchemy.orm import Session

from app.models.inspection_stat import InspectionStat
from app.services.issue_category import CATEGORY_LABELS_TR, IssueCategory

logger = logging.getLogger(__name__)


def _is_missing_table(exc: ProgrammingError) -> bool:
    """
    Hata "tablo yok" mu, yoksa gercek bir sorun mu?

    Ayrimi yapmak sart: her ProgrammingError'i yutmak, yazim hatasi olan
    bir sorguyu da sessizce "veri yok" diye gosterirdi.
    """
    return type(getattr(exc, "orig", None)).__name__ == "UndefinedTable"

#: MOT'un HİÇ ölçmediği kategoriler.
#
# DVSA'nın bileşen ağacında binek araçlar için MOTOR ve ŞANZIMAN bölümü
# yoktur. Muayene motorun içine bakmaz; yol güvenliğine bakar.
#
# Bu liste `seed/mot_config.py` içinde tanımlıydı ama artık çalışma zamanında
# da gerekiyor (arayüz "bu veri motoru kapsamaz" demeli) ve `app/` katmanı
# `seed/` katmanından import etmez -- veri hattı olmadan da çalışmalı.
# Tanım buraya taşındı; mot_config buradan alıyor.
#
# Bunu söylememek şu yalana yol açardı: kullanıcı raporda motor satırı
# görmeyince "motorda sorun yok" sanar. Oysa ölçülmemiş.
MOT_UNCOVERED_CATEGORIES: frozenset[IssueCategory] = frozenset(
    {IssueCategory.ENGINE, IssueCategory.TRANSMISSION}
)


def uncovered_category_labels() -> list[str]:
    """Arayüzde gösterilecek Türkçe adlar -- sıra deterministik."""
    return sorted(CATEGORY_LABELS_TR[c] for c in MOT_UNCOVERED_CATEGORIES)

#: Yayınlanabilir en düşük test sayısı.
#
# InspectionStat.is_statistically_usable ile aynı eşik, ama filtreyi SQL
# tarafında da uyguluyoruz: 30 testin altındaki bir oranı önce çekip sonra
# elemek, büyük tabloda gereksiz iş demek.
MIN_TEST_COUNT = 30

#: Kullanıcıya gösterilecek en fazla kategori.
#
# Rapor zaten uzun; en riskli birkaç sistem, tam listeden daha okunur.
MAX_CATEGORIES = 6

#: Bu değerin altındaki fark "sinyal" değil, gürültüdür.
#
# 1.0 tam ortalama demek. 1.15'in altını "riskli" diye sunmak, istatistiksel
# olarak ayırt edilemeyen bir farkı uyarıya dönüştürmek olurdu -- puanlama
# sistemini kaldırırken düzelttiğimiz hatanın aynısı.
MIN_RELATIVE_RISK = 1.15


def _age_from_year(year: int | None) -> int | None:
    """Aracın bugünkü yaşı. Yıl verilmemişse yaş da bilinmez."""
    if not year:
        return None
    age = date.today().year - year
    return age if age >= 0 else None


@dataclass
class InspectionLookup:
    """
    Muayene sorgusunun sonucu -- yalnızca listelenecek satırlar değil.

    `has_data` ayrı tutuluyor çünkü boş bir `stats` listesi iki farklı
    şey anlamına gelebilir ve ikisi kullanıcıya AYNI ŞEKİLDE söylenemez:
      * bu model için hiç (istatistiksel olarak kullanılabilir) muayene
        verisi yok -> "veri yok"
      * veri var, ama hiçbir sistem ortalamanın belirgin üstünde değil ->
        bu bir BİLGİ, sessizlik değil
    Eskiden ikisi de boş liste olarak dönüyor ve rapor hiçbir şey
    göstermiyordu; "veri yok" ile "sorun görünmüyor" ayırt edilemiyordu.
    """

    stats: list[InspectionStat] = field(default_factory=list)
    has_data: bool = False
    # Atıf, gösterilen satırlardan değil KULLANILAN veriden türetilir:
    # "hiçbir sistem ortalamanın üstünde değil" de bu veriye dayanan bir
    # ifadedir ve OGL v3.0 onun için de atıf ister.
    sources: list[str] = field(default_factory=list)


def find_inspection_stats(
    db: Session,
    brand: str,
    model: str,
    year: int | None = None,
    limit: int = MAX_CATEGORIES,
) -> list[InspectionStat]:
    """Yayınlanabilir muayene istatistikleri (bkz. inspection_lookup)."""
    return inspection_lookup(db, brand=brand, model=model, year=year, limit=limit).stats


def inspection_lookup(
    db: Session,
    brand: str,
    model: str,
    year: int | None = None,
    limit: int = MAX_CATEGORIES,
) -> InspectionLookup:
    """
    Bir araç için yayınlanabilir muayene istatistiklerini döndürür.

    Yaş eşleştirmesi neden önemli: arıza oranı yaşla çok güçlü değişir
    (8 yaşında %8, 15 yaşında %30). Bir aracın oranını farklı yaştaki bir
    grubun oranıyla kıyaslamak, yaşlanmayı marka kusuru gibi gösterirdi.
    Bu yüzden kullanıcının aracının yaşına EN YAKIN kayıt seçilir.
    """
    stmt = select(InspectionStat).where(
        InspectionStat.brand.ilike(brand.strip()),
        InspectionStat.model.ilike(model.strip()),
        InspectionStat.test_count >= MIN_TEST_COUNT,
    )
    try:
        rows = list(db.execute(stmt).scalars().all())
    except ProgrammingError as exc:
        if not _is_missing_table(exc):
            raise
        # MIGRATION UYGULANMAMIS.
        #
        # Muayene istatistikleri raporun TAMAMLAYICI parcasi; cekirdek deger
        # kronik ariza kayitlarinda. Eksik bir yan tablo yuzunden raporun
        # tamamini 500 ile dusurmek, kullaniciyi calisabilecek bir urunden
        # mahrum birakiyordu -- nitekim gercekte oldu: `alembic upgrade head`
        # calistirilmamis bir kurulumda "Sunucuda hata oluştu" cikiyordu.
        #
        # Sessizce yutmuyoruz: gunluge net bir uyari yaziliyor. Kullanici
        # calisan raporu goruyor, gelistirici eksik migration'i goruyor.
        db.rollback()  # basarisiz sorgu oturumu kilitler; sonraki yazma icin sart
        logger.warning(
            "inspection_stats tablosu yok -- muayene istatistikleri atlandı. "
            "`alembic upgrade head` çalıştırın."
        )
        return InspectionLookup()
    if not rows:
        return InspectionLookup()

    age = _age_from_year(year)
    if age is not None:
        # Her kategoriden YALNIZCA bir kayıt: kullanıcının yaşına en yakın
        # olanı. Aksi hâlde aynı kategori altı farklı yaş için altı kez
        # listelenirdi.
        best: dict[str, InspectionStat] = {}
        for row in rows:
            current = best.get(row.category)
            if current is None or abs(row.vehicle_age_years - age) < abs(
                current.vehicle_age_years - age
            ):
                best[row.category] = row
        rows = list(best.values())
    else:
        # Yaş bilinmiyorsa kategori başına EN ÇOK TESTE dayanan kaydı al --
        # en güvenilir ölçüm o.
        best = {}
        for row in rows:
            current = best.get(row.category)
            if current is None or row.test_count > current.test_count:
                best[row.category] = row
        rows = list(best.values())

    # Ortalamanın altında ya da ortalamaya çok yakın kalanlar gösterilmez:
    # bunlar "sorun" değil. Kullanıcıya yalnızca dikkat etmesi gereken
    # sistemleri söylüyoruz.
    sources = attribution_notes(rows)
    rows = [r for r in rows if r.relative_risk >= MIN_RELATIVE_RISK]
    rows.sort(key=lambda r: (-r.relative_risk, -r.test_count))
    # has_data, eşik ELEMESİNDEN ÖNCEKİ duruma bakar: "kullanılabilir veri
    # vardı ama hiçbiri ortalamanın belirgin üstünde değildi" de bir bulgu.
    return InspectionLookup(stats=rows[:limit], has_data=True, sources=sources)


def attribution_notes(stats: list[InspectionStat]) -> list[str]:
    """
    Kayıtların taşıdığı lisans atıflarını tekilleştirir.

    OGL v3.0 atfı ZORUNLU kılıyor. Atıf kaydın kendi alanında tutuluyor
    (source_note nullable değil) ama arayüzde her kartın altına aynı metni
    altı kez basmak da okunmaz. Bu yüzden benzersiz atıflar bir kez, raporun
    sonunda gösterilir.
    """
    seen: list[str] = []
    for stat in stats:
        note = (stat.source_note or "").strip()
        if note and note not in seen:
            seen.append(note)
    return seen
