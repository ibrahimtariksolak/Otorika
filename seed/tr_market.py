"""
Türkiye pazarı marka kaydı -- hangi markanın hangi veri kaynağından
doldurulabileceğinin TEK doğruluk kaynağı.

Neden ayrı bir dosya: veri hatlarının her biri (NHTSA, UK MOT, crowdsource)
farklı bir pazarın verisine dayanıyor ve hiçbiri Türkiye pazarının tamamını
kapsamıyor. Bu eşleşme kodun içine dağılırsa, "Renault neden boş?" sorusunun
cevabı üç ayrı dosyada aranır. Burada tek yerde ve gerekçesiyle duruyor.

Kapsam gerçeği (2026):

  NHTSA (ABD)  : Renault, Peugeot, Citroen, Opel, Skoda, Seat, Cupra, Dacia,
                 DS, MG, BYD, Chery, Omoda, Jaecoo, Togg YOK. ABD'de
                 satılmıyorlar. Buna karşılık motor/şanzıman/elektronik
                 şikayetlerinde en zengin kaynak.
  UK MOT       : Yukarıdakilerin çoğunu kapsar (Opel -> Vauxhall adıyla).
                 Ama muayene verisi olduğu için yalnızca fren, süspansiyon,
                 korozyon, aydınlatma ve emisyon hakkında bilgi verir --
                 şanzıman ve motor içi hakkında hiçbir şey söylemez.
  Crowdsource  : Togg ve Hongqi gibi yalnızca TR/ÇİN pazarında olan markalar
                 ile TR'ye özgü motor varyantları için TEK kaynak.

Yani üç hat birbirinin yedeği değil, tamamlayıcısıdır.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Segment(str, Enum):
    """
    Markanın ikinci el pazarındaki ağırlığı.

    Veri toplama sırasını belirlemek için var: 300 kayıtlık bir veritabanında
    Bentley'e harcanan her satır, Renault Clio'ya harcanmamış demektir.
    """

    VOLUME = "volume"      # yüksek hacim -- veri toplamada birinci öncelik
    MAINSTREAM = "mainstream"  # düzenli satılan, ikinci el hacmi olan
    PREMIUM = "premium"    # premium segment, sınırlı hacim
    NICHE = "niche"        # egzotik/lüks -- ikinci el hacmi ihmal edilebilir
    NEW_ENTRANT = "new_entrant"  # pazara yeni girmiş, ikinci el hacmi henüz yok


@dataclass(frozen=True)
class BrandCoverage:
    """Bir markanın hangi kaynaklardan doldurulabileceği."""

    name: str
    segment: Segment
    # NHTSA'daki büyük harfli marka adı; ABD'de satılmıyorsa None.
    nhtsa: str | None = None
    # UK MOT verisindeki marka adı; İngiltere'de satılmıyorsa None.
    # Opel'in İngiltere'deki karşılığı Vauxhall'dır -- aynı araç, farklı rozet.
    mot: str | None = None
    note: str = ""

    @property
    def sources(self) -> list[str]:
        found = []
        if self.nhtsa:
            found.append("nhtsa")
        if self.mot:
            found.append("mot")
        # Crowdsource her marka için geçerli; dış kaynağı olmayanlar için
        # ise TEK seçenektir.
        found.append("community")
        return found


# Sıralama kasıtlı: hacim sırasına yakın. Veri toplama bu sırayı takip eder.
TR_BRANDS: tuple[BrandCoverage, ...] = (
    # ---------------------------------------------------------------- hacim
    BrandCoverage(
        "Renault", Segment.VOLUME, nhtsa=None, mot="RENAULT",
        note="Pazar lideri ama ABD'de 1987'den beri satılmıyor -- NHTSA'da "
             "hiç kaydı yok. Clio/Megane hacmi düşünülünce MOT hattı bu "
             "marka için tek başına gerekçe.",
    ),
    BrandCoverage("Volkswagen", Segment.VOLUME, nhtsa="VOLKSWAGEN", mot="VOLKSWAGEN"),
    BrandCoverage(
        "Fiat", Segment.VOLUME, nhtsa="FIAT", mot="FIAT",
        note="Egea TR'ye özel isim; ABD/İngiltere'de Tipo olarak satılır.",
    ),
    BrandCoverage("Toyota", Segment.VOLUME, nhtsa="TOYOTA", mot="TOYOTA"),
    BrandCoverage("Hyundai", Segment.VOLUME, nhtsa="HYUNDAI", mot="HYUNDAI"),
    BrandCoverage("Peugeot", Segment.VOLUME, nhtsa=None, mot="PEUGEOT"),
    BrandCoverage("Skoda", Segment.VOLUME, nhtsa=None, mot="SKODA"),
    BrandCoverage("Citroen", Segment.VOLUME, nhtsa=None, mot="CITROEN"),
    BrandCoverage(
        "Opel", Segment.VOLUME, nhtsa=None, mot="VAUXHALL",
        note="İngiltere'de Vauxhall rozetiyle satılır; Corsa/Astra/Insignia "
             "aynı araçtır. ABD'deki Buick rebadge'leri ise farklı nesil ve "
             "farklı motor -- bilerek eşlenmedi.",
    ),
    BrandCoverage("Dacia", Segment.VOLUME, nhtsa=None, mot="DACIA"),
    BrandCoverage("Ford", Segment.VOLUME, nhtsa="FORD", mot="FORD"),
    BrandCoverage("Honda", Segment.MAINSTREAM, nhtsa="HONDA", mot="HONDA"),
    BrandCoverage("Nissan", Segment.MAINSTREAM, nhtsa="NISSAN", mot="NISSAN"),
    BrandCoverage("Kia", Segment.MAINSTREAM, nhtsa="KIA", mot="KIA"),
    BrandCoverage("Seat", Segment.MAINSTREAM, nhtsa=None, mot="SEAT"),
    BrandCoverage("Mazda", Segment.MAINSTREAM, nhtsa="MAZDA", mot="MAZDA"),
    BrandCoverage("Mitsubishi", Segment.MAINSTREAM, nhtsa="MITSUBISHI", mot="MITSUBISHI"),
    BrandCoverage(
        "Suzuki", Segment.MAINSTREAM, nhtsa="SUZUKI", mot="SUZUKI",
        note="ABD satışı 2013'te bitti; NHTSA'da yalnızca eski nesil kaydı var.",
    ),
    BrandCoverage("Chevrolet", Segment.MAINSTREAM, nhtsa="CHEVROLET", mot=None),
    BrandCoverage("Jeep", Segment.MAINSTREAM, nhtsa="JEEP", mot="JEEP"),
    BrandCoverage("Cupra", Segment.MAINSTREAM, nhtsa=None, mot="CUPRA"),
    # -------------------------------------------------------------- premium
    BrandCoverage("Mercedes-Benz", Segment.PREMIUM, nhtsa="MERCEDES-BENZ", mot="MERCEDES-BENZ"),
    BrandCoverage("BMW", Segment.PREMIUM, nhtsa="BMW", mot="BMW"),
    BrandCoverage("Audi", Segment.PREMIUM, nhtsa="AUDI", mot="AUDI"),
    BrandCoverage("Volvo", Segment.PREMIUM, nhtsa="VOLVO", mot="VOLVO"),
    BrandCoverage("Mini", Segment.PREMIUM, nhtsa="MINI", mot="MINI"),
    BrandCoverage("Lexus", Segment.PREMIUM, nhtsa="LEXUS", mot="LEXUS"),
    BrandCoverage("Land Rover", Segment.PREMIUM, nhtsa="LAND ROVER", mot="LAND ROVER"),
    BrandCoverage("Alfa Romeo", Segment.PREMIUM, nhtsa="ALFA ROMEO", mot="ALFA ROMEO"),
    BrandCoverage("DS", Segment.PREMIUM, nhtsa=None, mot="DS"),
    BrandCoverage("Porsche", Segment.PREMIUM, nhtsa="PORSCHE", mot="PORSCHE"),
    BrandCoverage("Tesla", Segment.PREMIUM, nhtsa="TESLA", mot="TESLA"),
    # -------------------------------------------------- pazara yeni girenler
    BrandCoverage(
        "MG", Segment.NEW_ENTRANT, nhtsa=None, mot="MG",
        note="ABD'de yok ama İngiltere'de köklü; MOT verisi zengin.",
    ),
    BrandCoverage("BYD", Segment.NEW_ENTRANT, nhtsa=None, mot="BYD"),
    BrandCoverage("Omoda", Segment.NEW_ENTRANT, nhtsa=None, mot="OMODA"),
    BrandCoverage("Jaecoo", Segment.NEW_ENTRANT, nhtsa=None, mot="JAECOO"),
    BrandCoverage(
        "Chery", Segment.NEW_ENTRANT, nhtsa=None, mot=None,
        note="İngiltere'ye Omoda/Jaecoo alt markalarıyla girdi; Chery "
             "rozetiyle MOT kaydı yok. Yalnızca crowdsource.",
    ),
    BrandCoverage(
        "Togg", Segment.NEW_ENTRANT, nhtsa=None, mot=None,
        note="Yalnızca TR pazarında. Hiçbir yabancı açık veri kaynağında "
             "yok -- kullanıcı bildirimi TEK kaynak.",
    ),
    BrandCoverage("KG Mobility", Segment.NEW_ENTRANT, nhtsa=None, mot="SSANGYONG"),
    # ------------------------------------------------------------------ niş
    # İkinci el hacmi ihmal edilebilir. Veri toplamada en son sırada;
    # tamamen dışlanmadılar çünkü sorgu geldiğinde "kayıt yok" demek yerine
    # bir şey gösterebilmek daha iyi.
    BrandCoverage("Maserati", Segment.NICHE, nhtsa="MASERATI", mot="MASERATI"),
    BrandCoverage("Ferrari", Segment.NICHE, nhtsa="FERRARI", mot="FERRARI"),
    BrandCoverage("Lamborghini", Segment.NICHE, nhtsa="LAMBORGHINI", mot="LAMBORGHINI"),
    BrandCoverage("Aston Martin", Segment.NICHE, nhtsa="ASTON MARTIN", mot="ASTON MARTIN"),
    BrandCoverage("Bentley", Segment.NICHE, nhtsa="BENTLEY", mot="BENTLEY"),
    BrandCoverage("Alpine", Segment.NICHE, nhtsa=None, mot="ALPINE"),
    BrandCoverage(
        "Hongqi", Segment.NICHE, nhtsa=None, mot=None,
        note="Yalnızca crowdsource.",
    ),
)


BRANDS_BY_NAME: dict[str, BrandCoverage] = {b.name: b for b in TR_BRANDS}


def nhtsa_brand_map() -> dict[str, str]:
    """NHTSA marka adı -> Otorika marka adı (yalnızca ABD'de satılanlar)."""
    return {b.nhtsa: b.name for b in TR_BRANDS if b.nhtsa}


def mot_brand_map() -> dict[str, str]:
    """UK MOT marka adı -> Otorika marka adı (yalnızca İngiltere'de satılanlar)."""
    return {b.mot: b.name for b in TR_BRANDS if b.mot}


def brands_without_external_source() -> list[str]:
    """
    Hiçbir dış açık veri kaynağında bulunmayan markalar.

    Bunlar için veritabanı yalnızca kullanıcı bildirimiyle dolabilir; ürün
    tarafında da bu markalarda "kayıt yok" görme olasılığı yüksek olduğu
    için bildirim çağrısını öne çıkarmak mantıklı.
    """
    return [b.name for b in TR_BRANDS if not b.nhtsa and not b.mot]
