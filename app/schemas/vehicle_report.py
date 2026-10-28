"""
Satın alma öncesi araç raporu şemaları.

PUAN YOK -- bilinçli bir karar. Rapor eskiden 0-100 arası bir skor ve
"ALINABİLİR / DİKKATLİ OLUN" hükmü döndürüyordu; ikisi de kaldırıldı.
Gerekçe `app/services/vehicle_report_service.py` başlığında.

Kısaca: şikayet sayısı bir kesirin yalnızca PAYI. Kaç aracın yolda
olduğunu bilmediğimiz için "34 kayıt"ın ne kadar kötü olduğunu
söyleyemeyiz -- ve en çok satan araç en çok şikayeti topladığı için
skor, güvenilirliği değil satış hacmini ölçüyordu.
"""
from pydantic import BaseModel, ConfigDict

from app.schemas.chronic_issue import ChronicIssueRead


class CategorySummaryRead(BaseModel):
    """Bir sistemde kaç kayıt olduğu. Puan alanı BİLEREK yok."""

    model_config = ConfigDict(from_attributes=True)

    category: str
    label: str
    issue_count: int
    # Fren ve direksiyon/süspansiyon: bu kategorilerdeki kayıt, sayıdan
    # bağımsız olarak ayrıca vurgulanır -- yolda kalma değil kaza riski.
    safety_critical: bool
    # Bu sistemde neye bakılacağı: en çok doğrulanmış birkaç kayıt.
    top_issues: list[ChronicIssueRead] = []


class InspectionStatRead(BaseModel):
    """
    Zorunlu muayeneden gelen ARIZA ORANI. Kronik arıza kaydından farklı bir
    şey söyler ve arayüzde ayrı gösterilir.

    Kronik arıza kaydı: "1.2 PureTech'te zincir gerdirici sesi yapar, sebebi
    şu" -- anlatı, NEDEN'i söyler, doğrulanabilirliği tartışılır.
    Muayene istatistiği: "fren kaynaklı kalma oranı ortalamanın 1,8 katı" --
    ölçüm, NEDEN'i söylemez ama devlet kaydına dayanır.

    `failure_rate` TEK BAŞINA yayınlanmaz; arayüz `relative_risk` gösterir.
    "%18 fren arızası" anlamsızdır -- ortalama %12 ise kötü, %25 ise iyidir.
    """

    model_config = ConfigDict(from_attributes=True)

    category: str
    # Muayene rejiminin kendi bileşen adı ("Fren diski"). Kategoriden daha
    # somut: kullanıcı için doğrudan bir kontrol maddesine dönüşür.
    component_label: str
    # Ortalamaya göre konum. 1.0 = ortalama, 1.8 = 1,8 kat sık.
    relative_risk: float
    failure_rate: float
    baseline_rate: float
    # Kaç test üzerinden: güven seviyesinin kendisi. 40 test üzerinden %25
    # ile 40.000 test üzerinden %25 aynı şey değildir.
    test_count: int
    vehicle_age_years: int
    data_year: int


class VehicleReportRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    brand: str
    model: str
    engine_code: str | None
    year: int | None
    mileage_km: int | None

    known_issues: list[ChronicIssueRead]
    category_summaries: list[CategorySummaryRead]
    top_risks: list[ChronicIssueRead]
    seller_questions: list[str]
    inspection_checklist: list[str]

    # --- Veri kapsamı ---------------------------------------------------
    #
    # Rapor puan vermediği için, "ne kadar bilgiye dayanıyor" sorusunun
    # cevabını açıkça vermek zorunda. Arayüz bu sayıları göstermelidir.
    issue_count: int
    # Seçilen motora AİT kayıt sayısı.
    engine_specific_count: int
    # Motoru belirtilmemiş, model geneline ait kayıt sayısı. NHTSA
    # verisinin %77'sinde motor kodu yok; bunları "senin motorunun sorunu"
    # gibi sunmak yanıltıcı olurdu.
    model_wide_count: int
    safety_critical_count: int

    total_verifications: int
    # "low" | "medium" | "high" -- raporun kaç kayda dayandığının dürüst özeti
    data_confidence: str

    # --- Muayene istatistikleri ------------------------------------------
    #
    # Kronik arıza kaydı olmayan araçlarda TEK veri kaynağı bu olabilir:
    # Renault, Peugeot, Citroën, Dacia, Škoda, Seat, Opel ABD'de satılmadığı
    # için NHTSA'da hiç kayıtları yok.
    inspection_stats: list[InspectionStatRead] = []
    # OGL v3.0 atfı ZORUNLU. Arayüz bunu göstermek durumunda.
    inspection_sources: list[str] = []
    # MOT'un ölçmediği kategoriler (motor, şanzıman). Söylenmezse kullanıcı
    # "motorda sorun yok" sanar -- oysa ölçülmemiş.
    inspection_uncovered: list[str] = []
    # Muayene verisi hiç yok mu, yoksa var ama hiçbir sistem ortalamanın
    # belirgin üstünde değil mi? İkisi de boş `inspection_stats` üretir;
    # arayüz onları farklı söylemek zorunda ("veri yok" ≠ "sorun yok").
    inspection_data_available: bool = False
