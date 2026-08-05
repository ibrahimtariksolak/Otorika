"""
NHTSA model adı ayrıştırma testleri -- veritabanı gerektirmez.

Bu hatanın maliyeti somut: gerçek veride 117 "Grand Cherokee" kaydı
`model="GRAND"`, 100 "Santa Fe" kaydı `model="SANTA"` olarak girmişti.
Kullanıcı "Grand Cherokee" arayınca hiçbir şey bulamıyordu — ürünün temel
işlevi kırılmıştı ve veri "dolu" göründüğü için fark edilmiyordu.
"""
import pytest

from seed.nhtsa_config import split_model_and_engine


@pytest.mark.parametrize(
    "brand,raw,model,engine",
    [
        # --- Adı gerçekten çok kelimeli olan modeller korunmalı -----------
        ("Jeep", "GRAND CHEROKEE", "GRAND CHEROKEE", None),
        ("Jeep", "GRAND CHEROKEE LIMITED", "GRAND CHEROKEE", "LIMITED"),
        ("Jeep", "GRAND WAGONEER", "GRAND WAGONEER", None),
        ("Hyundai", "SANTA FE", "SANTA FE", None),
        ("Hyundai", "SANTA FE SPORT", "SANTA FE", "SPORT"),
        ("Hyundai", "SANTA CRUZ", "SANTA CRUZ", None),
        ("Land Rover", "RANGE ROVER SPORT", "RANGE ROVER", "SPORT"),
        ("Ford", "TRANSIT CONNECT", "TRANSIT CONNECT", None),
        ("Ford", "BRONCO SPORT", "BRONCO SPORT", None),
        ("Chevrolet", "BOLT EV", "BOLT EV", None),
        ("Toyota", "COROLLA CROSS", "COROLLA CROSS", None),
        ("Toyota", "LAND CRUISER", "LAND CRUISER", None),
        ("BMW", "3 SERIES 320D", "3 SERIES", "320D"),
        # Tesla'nın TÜM modelleri "MODEL X" biçiminde; ilk-kelime kuralı
        # hepsini tek bir "MODEL" kovasına yığıyordu.
        ("Tesla", "MODEL S", "MODEL S", None),
        ("Tesla", "MODEL 3", "MODEL 3", None),
        ("Tesla", "MODEL Y LONG RANGE", "MODEL Y", "LONG RANGE"),
        # --- Tahrik varyantı MOTOR KODUNA ait; birleştirilmemeli ---------
        # "Accord Hybrid" ayrı bir model değil, Accord'un bir varyantıdır.
        ("Honda", "ACCORD HYBRID", "ACCORD", "HYBRID"),
        ("Toyota", "RAV4 PRIME", "RAV4", "PRIME"),
        ("Toyota", "CAMRY HYBRID", "CAMRY", "HYBRID"),
        # --- Sıradan durumlar --------------------------------------------
        ("Toyota", "COROLLA 1.8", "COROLLA", "1.8"),
        ("Volkswagen", "GOLF GTI", "GOLF", "GTI"),
        ("Ford", "F-150", "F-150", None),
        ("Ford", "  focus   1.6  ", "FOCUS", "1.6"),
    ],
)
def test_split_model_and_engine(brand, raw, model, engine):
    assert split_model_and_engine(brand, raw) == (model, engine)


def test_longer_multiword_name_wins():
    """
    'GRAND CHEROKEE' ile 'GRAND WAGONEER' aynı kelimeyle başlar; eşleşme
    uzundan kısaya bakmazsa yanlış modele düşer.
    """
    assert split_model_and_engine("Jeep", "GRAND WAGONEER L")[0] == "GRAND WAGONEER"


def test_multiword_list_is_brand_scoped():
    """
    'MODEL S' yalnızca Tesla için anlamlı. Başka markada aynı metin
    gelirse sıradan kural işlemeli.
    """
    assert split_model_and_engine("Ford", "MODEL S") == ("MODEL", "S")


def test_empty_input():
    assert split_model_and_engine("Toyota", "   ") == ("", None)
