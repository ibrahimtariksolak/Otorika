"""
Muayene Istatistikleri -- istatistiksel guvenilirlik verisi.

NEDEN AYRI BIR TABLO:

ChronicIssue anlatisal bir iddiadir: "1.2 PureTech motorlarda zincir
gerdirici sesi yapar, sebebi sudur, maliyeti sudur." Kaynagi editoryel
arastirma ya da kullanici beyanidir; dogrulanabilirligi tartisilir ama
NEDEN'i acikladigi icin kullaniciya ne yapacagini soyler.

InspectionStat ise istatistiksel bir olcumdur: "2016 model Peugeot 308'lerin
%18'i muayenede fren kaleminden kaldi." Kaynagi bir devletin zorunlu arac
muayenesi kayitlaridir; dogrulanabilirligi cok yuksektir ama NEDEN'i
soylemez -- yalnizca ne siklikta oldugunu soyler.

Ikisi ayni tabloya konursa iki sey birden bozulur:
  1. Skorlama: bir kaydin "22 puan dusurmesi" anlatisal kayit icin
     tasarlandi; %18 oran icin anlamsiz.
  2. Arayuz: kullaniciya "bu bilgi ne kadar guvenilir ve ne ise yarar"
     sorusunun cevabi verilemez hale gelir.

Bu, recall verisi icin de vardigimiz sonucun aynisi: farkli epistemik
kategoriler ayni kovaya konmamali.

BASELINE NEDEN ZORUNLU:

"%18 fren arizasi" tek basina anlamsizdir. Ortalama %12 ise kotu, %25 ise
iyidir. Bu yuzden her kayit, AYNI YAS grubundaki tum araclarin ortalamasini
da tasir. Arayuzde gosterilen sey mutlak oran degil, orana gore konumdur:
"ortalamanin 1.5 kati". Baseline'siz bir oran yayinlamak, kullaniciyi
yanlis yonlendirmenin en kolay yoludur.
"""
import enum

from sqlalchemy import Enum, Index, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class InspectionSourceType(str, enum.Enum):
    """
    Istatistigin geldigi zorunlu muayene rejimi.

    Ayri degerler tutuyoruz cunku rejimler ayni seyi olcmez: UK MOT yol
    guvenligi odaklidir (fren, suspansiyon, korozyon, aydinlatma, emisyon)
    ve sanziman/motor ici hakkinda HICBIR SEY soylemez. Kaynak belirtmeden
    "motor skoru" yayinlamak, olculmemis bir seyi olculmus gibi gostermek
    olurdu.
    """

    # UK DVSA anonim MOT verisi -- Open Government Licence v3.0.
    # Ticari kullanim serbest, atif zorunlu.
    UK_MOT = "uk_mot"


class InspectionStat(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "inspection_stats"

    brand: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    model: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    # MOT verisinde motor kodu yok; yakit tipi + silindir hacmi var. Bu alan
    # cogu kayitta None kalir ve rapor eslesmesi marka+model uzerinden yapilir.
    engine_code: Mapped[str | None] = mapped_column(String(50), index=True, nullable=True)

    year_from: Mapped[int | None] = mapped_column(Integer, nullable=True)
    year_to: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # IssueCategory degeri (engine/brakes/suspension...). Enum yerine string:
    # kategori sozlugu app.services.issue_category'de yasiyor ve orasi
    # veritabanindan bagimsiz kalmali.
    category: Mapped[str] = mapped_column(String(30), index=True, nullable=False)
    # Muayene rejiminin kendi bilesen adi ("Brake discs"), Turkcelestirilmis.
    # Kategori kaba, bu ayrintili: kullaniciya "fren" yerine "fren diski"
    # demek somut bir kontrol maddesine donusur.
    component_label: Mapped[str] = mapped_column(String(255), nullable=False)

    # Aracin muayene anindaki yasi. Ariza orani yasla cok guclu degistigi
    # icin (8 yasinda %8, 15 yasinda %30) yas belirtmeden oran yayinlamak
    # yaniltici olur.
    vehicle_age_years: Mapped[int] = mapped_column(Integer, index=True, nullable=False)

    # Payda ve pay. Ham sayilari da tutuyoruz cunku orani yeniden hesaplamak
    # gerekebilir ve "kac test uzerinden" bilgisi guven seviyesinin kendisidir:
    # 40 test uzerinden %25 ile 40.000 test uzerinden %25 ayni sey degil.
    test_count: Mapped[int] = mapped_column(Integer, nullable=False)
    failure_count: Mapped[int] = mapped_column(Integer, nullable=False)
    failure_rate: Mapped[float] = mapped_column(Numeric(6, 4), nullable=False)

    # Ayni yas + ayni kategorideki TUM araclarin ortalamasi. Bkz. modul
    # basligindaki "BASELINE NEDEN ZORUNLU" notu.
    baseline_rate: Mapped[float] = mapped_column(Numeric(6, 4), nullable=False)

    source_type: Mapped[InspectionSourceType] = mapped_column(
        Enum(
            InspectionSourceType,
            name="inspection_source_type",
            values_callable=lambda enum_cls: [e.value for e in enum_cls],
        ),
        nullable=False,
    )
    # Lisans atfi burada tutulur. OGL v3.0 atfi ZORUNLU kilar; kayittan
    # ayri bir yerde tutmak, veri disari aktarildiginda atfin kaybolmasi
    # demektir.
    source_note: Mapped[str] = mapped_column(Text, nullable=False)
    # Verinin ait oldugu takvim yili (2024 MOT dosyasi -> 2024).
    data_year: Mapped[int] = mapped_column(Integer, index=True, nullable=False)

    __table_args__ = (
        # Rapor sorgusu her zaman marka+model ile baslar, sonra yas filtreler.
        Index("ix_inspection_stats_lookup", "brand", "model", "vehicle_age_years"),
    )

    @property
    def relative_risk(self) -> float:
        """
        Ortalamaya gore konum. 1.0 = ortalama, 2.0 = iki kati sik ariza.

        Kullaniciya gosterilmesi gereken sayi budur; mutlak oran degil.
        """
        baseline = float(self.baseline_rate or 0)
        if baseline <= 0:
            return 1.0
        return float(self.failure_rate) / baseline

    @property
    def is_statistically_usable(self) -> bool:
        """
        Yayinlanacak kadar veri var mi?

        30 testin altinda tek bir aracin arizasi orani %3'ten fazla oynatir.
        Boyle bir orani "bu model fren yapmiyor" diye sunmak, veri
        gorunumlu bir uydurmadir.
        """
        return self.test_count >= 30
