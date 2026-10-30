"""
Editoryal oncelik listesinin siralama mantigi -- veritabani gerektirmez.

Liste yanlis siralanirsa editoryal emek yanlis araca gider: hacimli bir
markanin bosluklu modeli nis bir markanin modelinden once gelmeli, NHTSA
(ABD) kaydi Turkiye kapsami SAYILMAMALI ve Avrupa'da hic gorulmeyen ABD
modelleri (F-150, E-450) listeyi isgal etmemeli.
"""
from scripts.coverage_gaps import US_ONLY, ModelCoverage, rank_gaps


def test_us_only_records_do_not_count_as_turkish_coverage():
    row = ModelCoverage("Ford", "Focus", 0, 47, True, inspection_tests=5000)
    assert row.gap == "yalnizca ABD verisi"
    assert rank_gaps([row]) == [row], "ABD verisi olan Avrupa modeli is listesinde kalmali"


def test_us_market_models_are_excluded_from_worklist():
    """Yalnizca NHTSA'da olup Ingiltere muayenesinde hic gorulmeyen model."""
    truck = ModelCoverage("Ford", "F-650", 0, 7, False)
    assert truck.gap == US_ONLY
    assert rank_gaps([truck]) == []


def test_models_with_turkish_records_are_not_gaps():
    row = ModelCoverage("Renault", "Clio", 4, 0, True)
    assert rank_gaps([row]) == []


def test_volume_brand_comes_before_niche_brand():
    niche = ModelCoverage("Bentley", "Bentayga", 0, 0, True, inspection_tests=900)
    volume = ModelCoverage("Renault", "Megane", 0, 3, True, inspection_tests=80)
    assert rank_gaps([niche, volume]) == [volume, niche]


def test_within_segment_zero_records_first_then_more_common_cars():
    only_us_common = ModelCoverage("Fiat", "500", 0, 12, True, inspection_tests=9000)
    only_us_rare = ModelCoverage("Fiat", "Qubo", 0, 2, True, inspection_tests=300)
    no_records = ModelCoverage("Fiat", "Panda", 0, 0, True, inspection_tests=100)
    assert rank_gaps([only_us_rare, only_us_common, no_records]) == [
        no_records,
        only_us_common,
        only_us_rare,
    ]


def test_brand_without_inspection_mapping_is_not_judged():
    """Chevrolet'nin muayene eslemesi yok; "muayenede yok" onun icin sinyal degil."""
    row = ModelCoverage("Chevrolet", "Cruze", 0, 20, False)
    assert row.gap == "yalnizca ABD verisi"
