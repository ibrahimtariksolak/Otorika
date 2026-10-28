"""
Satın alma öncesi araç raporu — tamamen deterministik, LLM çağrısı YOK.

Neden LLM yok: bu rapor rakip uygulamaların vitrin ekranının karşılığı ve her
açılışta yeniden üretiliyor. LLM'e bağlamak (a) her sorguda para harcamak,
(b) aynı araç için farklı cevaplar üretmek, (c) kaynağı gösterilemeyen
iddialar ortaya atmak demekti. Bunun yerine rapordaki her cümle mevcut
`chronic_issues` kayıtlarından türetiliyor -- yani her ifadenin arkasında
`verification_count` ve `source_note` ile izlenebilir bir kayıt var.

PUAN VERİLMEZ -- ve bu bilinçli bir karar.

Rapor eskiden 0-100 arası bir skor ve "ALINABİLİR / DİKKATLİ OLUN" gibi
bir hüküm üretiyordu. İkisi de kaldırıldı, çünkü elimizdeki şikayet
sayısı bir kesirin yalnızca PAYI: kaç aracın yolda olduğunu (payda)
bilmiyoruz. Sonuç, güvenilirliği değil SATIŞ HACMİNİ ölçüyordu --
dünyanın en çok satan otomobili en çok şikayeti de topladığı için
Toyota Corolla 63 kayıtla "DİKKATLİ OLUN", yılda birkaç yüz satan bir
araç 3 kayıtla "temiz" görünüyordu.

Aynı ilkeyi muayene verisinde (inspection_stats) zaten uyguluyoruz:
orada payda (test_count) ve baseline var, o yüzden orada oran yayınlamak
meşru. Burada yok, dolayısıyla oran da yok.

Rapor artık beş bölümden oluşur ve hepsi OLGUSALDIR:
  1. known_issues         -> eşleşen kronik arıza kayıtları
  2. category_summaries   -> hangi sistemde KAÇ kayıt var (puan değil)
  3. top_risks            -> en çok doğrulanmış 5 kayıt
  4. seller_questions     -> kayıtlardan üretilmiş, satıcıya sorulacak sorular
  5. inspection_checklist -> muayenede bakılacak maddeler

Ayrıca veri kapsamı açıkça bildirilir: kaç kayıt seçilen motora ait, kaçı
model geneline ait, kaçı güvenlik kategorisinde.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.chronic_issue import ChronicIssue
from app.services.inspection_stat_service import (
    inspection_lookup,
    uncovered_category_labels,
)
from app.services.issue_category import (
    CATEGORY_LABELS_TR,
    IssueCategory,
    categorize,
)

# Kontrol listesinde "kilometre yüksek" uyarısı için eşik. Skorlamada
# değil, yalnızca metinsel bir hatırlatmada kullanılır -- bu bir puan
# çarpanı değil, kullanıcıya somut bir soru sordurma amacı taşır.
_HIGH_MILEAGE_KM = 150_000


@dataclass
class CategorySummary:
    """
    Bir sistemde KAÇ kayıt olduğu -- puan DEĞİL.

    Puanlama neden kaldırıldı: elimizdeki şikayet sayısı bir kesirin
    yalnızca PAYI. Kaç aracın yolda olduğunu (payda) bilmediğimiz için
    "34 kayıt" ne kadar kötü olduğunu söylemez. Dünyanın en çok satan
    otomobili en çok şikayeti de toplar; Corolla 63 kayıtla "riskli",
    yılda 200 satan bir araç 3 kayıtla "temiz" görünüyordu.

    Aynı ilkeyi muayene verisinde (inspection_stats) zaten uyguluyoruz:
    orada payda (test_count) ve baseline var, o yüzden orada oran
    yayınlamak meşru. Burada yok.
    """

    category: IssueCategory
    label: str
    issue_count: int
    # Bu kategorideki kayıtlardan kaçı güvenlik açısından kritik bir
    # sistemde (fren, direksiyon/süspansiyon). Sayıdan daha bilgilendirici.
    safety_critical: bool = False
    # Bu sistemde NEYE bakılacağı: en çok doğrulanmış birkaç kayıt.
    # Karşılaştırma ekranı araçları sayıyla değil bununla yan yana koyar --
    # iki aracın ham kayıt sayısını kıyaslamak, kaldırdığımız skorun gizli
    # geri dönüşü olurdu (satış hacmini ölçer, güvenilirliği değil).
    top_issues: list[ChronicIssue] = field(default_factory=list)


#: Kategori başına örnek kayıt sayısı -- karşılaştırma sütunu okunur kalsın.
TOP_ISSUES_PER_CATEGORY = 3


@dataclass
class VehicleReport:
    brand: str
    model: str
    engine_code: str | None
    year: int | None
    mileage_km: int | None

    known_issues: list[ChronicIssue] = field(default_factory=list)
    category_summaries: list[CategorySummary] = field(default_factory=list)
    top_risks: list[ChronicIssue] = field(default_factory=list)
    seller_questions: list[str] = field(default_factory=list)
    inspection_checklist: list[str] = field(default_factory=list)

    # --- Veri kapsamı: kullanıcı neye baktığını bilmeli ---------------
    #
    # Rapor artık puan vermediği için, "ne kadar bilgiye dayanıyor"
    # sorusunun cevabı ürünün kendisi. Bu alanlar onu açıkça söyler.
    issue_count: int = 0
    # Seçilen motora AİT kayıt sayısı.
    engine_specific_count: int = 0
    # Motoru belirtilmemiş, model geneline ait kayıt sayısı. NHTSA
    # verisinin %77'sinde motor kodu yok; bunları "senin motorunun
    # sorunu" gibi göstermek yanıltıcı olurdu.
    model_wide_count: int = 0
    # Güvenlik açısından kritik sistemlerde (fren, direksiyon/süspansiyon)
    # kayıt sayısı -- toplam sayıdan daha anlamlı bir uyarı.
    safety_critical_count: int = 0
    total_verifications: int = 0
    data_confidence: str = "low"

    # --- Muayene istatistikleri (UK MOT) ------------------------------
    #
    # Kronik arıza kayıtlarından AYRI tutuluyor, çünkü farklı bir şey
    # söylüyorlar: kronik arıza kaydı "şu parça şu yüzden bozulur" der
    # (anlatı), muayene istatistiği "şu sistemden kalma oranı ortalamanın
    # 1,8 katı" der (ölçüm). İkisini aynı listeye koymak, kullanıcının
    # "bu bilgi ne kadar sağlam" sorusunu cevaplamasını imkânsızlaştırırdı.
    #
    # Bu veri özellikle kritik: kronik arıza kayıtlarının neredeyse tamamı
    # NHTSA'dan (ABD pazarı) geliyor ve Renault, Peugeot, Citroën, Dacia,
    # Škoda, Seat, Opel orada satılmıyor. Türkiye'nin en çok sürdüğü
    # arabalarda tek veri kaynağımız bu.
    inspection_stats: list = field(default_factory=list)
    # OGL v3.0 atfı zorunlu; arayüzde gösterilmek üzere taşınır.
    inspection_sources: list[str] = field(default_factory=list)
    # MOT'un ÖLÇMEDİĞİ kategoriler. DVSA'nın bileşen ağacında araçlar için
    # motor ve şanzıman bölümü yok. Bunu söylememek, "motor sorunu
    # görünmüyor" izlenimi bırakırdı -- ölçülmemiş bir şeyi ölçülmüş gibi
    # sunmak.
    inspection_uncovered: list[str] = field(default_factory=list)
    # Bu model için istatistiksel olarak kullanılabilir muayene verisi var
    # mı? `inspection_stats` boşken "veri yok" ile "veri var, hiçbir sistem
    # ortalamanın belirgin üstünde değil" durumlarını ayırır.
    inspection_data_available: bool = False





def _category_of(issue: ChronicIssue) -> IssueCategory:
    return categorize(
        title=issue.title,
        symptom=issue.symptom or "",
        probable_cause=issue.probable_cause or "",
        source_note=issue.source_note,
    )


#: Guvenlik acisindan kritik sistemler. Bu kategorilerdeki bir kayit,
#: sayidan bagimsiz olarak kullaniciya ayrica bildirilir: fren ya da
#: direksiyon arizasi yolda kalma degil KAZA riskidir.
SAFETY_CRITICAL_CATEGORIES: frozenset[IssueCategory] = frozenset(
    {IssueCategory.BRAKES, IssueCategory.SUSPENSION}
)


def _build_category_summaries(issues: list[ChronicIssue]) -> list[CategorySummary]:
    """
    Kategori basina KAYIT SAYISI -- puan degil.

    Puanlama kaldirildi cunku sikayet sayisi bir kesirin yalnizca PAYI:
    kac aracin yolda oldugunu bilmeden "34 kayit" ne kadar kotu oldugunu
    soylemez. Dunyanin en cok satan otomobili en cok sikayeti de toplar.

    Kaydi olmayan kategori listede GORUNMEZ. Eskiden gorunuyordu ve
    "kayit yok" yaziyordu; ama artik gosterilecek bir puan olmadigi icin
    bos satirlar yalnizca gurultu. Hangi sistemlerin tarandigi bilgisi
    rapor metninde veriliyor.
    """
    grouped: dict[IssueCategory, list[ChronicIssue]] = {}
    for issue in issues:
        grouped.setdefault(_category_of(issue), []).append(issue)

    summaries = [
        CategorySummary(
            category=category,
            label=CATEGORY_LABELS_TR[category],
            issue_count=len(members),
            safety_critical=category in SAFETY_CRITICAL_CATEGORIES,
            top_issues=sorted(
                members, key=lambda i: (-(i.verification_count or 0), i.title)
            )[:TOP_ISSUES_PER_CATEGORY],
        )
        for category, members in grouped.items()
    ]
    # Guvenlik kategorileri once, sonra kayit sayisina gore. Siralama
    # "en cok kayit en riskli" demek DEGIL -- yalnizca okuma sirasi.
    summaries.sort(key=lambda s: (not s.safety_critical, -s.issue_count, s.label))
    return summaries


def _seller_questions(issues: list[ChronicIssue]) -> list[str]:
    """
    Satıcıya sorulacak sorular -- her biri somut bir kronik arıza kaydından
    türetilir. Uydurma yok: kayıt yoksa soru da yok.

    Şablon kategori bazlıdır; kaydın başlığı soruya bağlam olarak eklenir,
    böylece soru "genel tavsiye" değil o araca özel olur.
    """
    templates = {
        IssueCategory.ENGINE: (
            "Motor tarafında bilinen '{title}' sorunu için bir işlem yapıldı mı? "
            "Yapıldıysa faturası var mı?"
        ),
        IssueCategory.TRANSMISSION: (
            "Şanzıman bakımı (yağ/filtre) ne zaman yapıldı? "
            "'{title}' belirtisi hiç yaşandı mı?"
        ),
        IssueCategory.SUSPENSION: (
            "Süspansiyon/yürüyen aksamda '{title}' kapsamında değişen parça oldu mu?"
        ),
        IssueCategory.ELECTRICAL: (
            "Elektrik/elektronik tarafta '{title}' ile ilgili bir uyarı lambası "
            "ya da arıza kaydı çıktı mı?"
        ),
        IssueCategory.BRAKES: (
            "Fren sisteminde '{title}' nedeniyle bir onarım/değişim yapıldı mı?"
        ),
        IssueCategory.FUEL: (
            "Yakıt sisteminde ('{title}') temizlik, enjektör bakımı ya da "
            "parça değişimi geçmişi var mı?"
        ),
        IssueCategory.BODY: (
            "Gövde/donanım tarafında '{title}' ile ilgili bir onarım yapıldı mı?"
        ),
        IssueCategory.OTHER: "'{title}' konusunda bilinen bir işlem yapıldı mı?",
    }

    questions: list[str] = []
    seen_categories: set[IssueCategory] = set()

    # Kategori başına en fazla bir soru -- aynı kategoriden 8 kayıt varsa
    # kullanıcıya 8 benzer soru göstermek işe yaramaz. En çok doğrulanmış
    # kayıt temsilci seçilir.
    for issue in sorted(issues, key=lambda i: -(i.verification_count or 0)):
        category = _category_of(issue)
        if category in seen_categories:
            continue
        seen_categories.add(category)
        questions.append(templates[category].format(title=issue.title))

    # Araca özel olmayan ama her ikinci el alımında sorulması gereken,
    # kayıt gerektirmeyen sorular. Bunlar kronik arıza iddiası içermez.
    questions.extend(
        [
            "Aracın bakımları yetkili serviste mi yapıldı, servis geçmişi kayıtlı mı?",
            "Değişen/boyalı parça var mı, hasar kaydı sorgulattınız mı?",
        ]
    )
    return questions


def _inspection_checklist(
    issues: list[ChronicIssue], mileage_km: int | None, year: int | None
) -> list[str]:
    """Muayene sırasında bakılacak maddeler. Kategoriye göre somutlaşır."""
    by_category = {
        IssueCategory.ENGINE: (
            "Motoru soğukken çalıştırıp ilk 30 saniyedeki sesi dinleyin "
            "(zincir/gerdirici tıkırtısı bu anda duyulur)."
        ),
        IssueCategory.TRANSMISSION: (
            "Test sürüşünde tüm vitesleri geçin; sarsıntı, gecikme ya da "
            "boşa geçme olup olmadığına dikkat edin."
        ),
        IssueCategory.SUSPENSION: (
            "Bozuk zeminde düşük hızda ilerleyip tıkırtı/gıcırtı dinleyin, "
            "lastik aşınmasının düzgün olup olmadığına bakın."
        ),
        IssueCategory.ELECTRICAL: (
            "Kontak açıkken tüm uyarı lambalarının yanıp söndüğünü, "
            "multimedya ve klimanın çalıştığını kontrol edin."
        ),
        IssueCategory.BRAKES: (
            "Fren pedalında titreşim/derinlik kaybı olup olmadığını, "
            "disk yüzeyinin düzgünlüğünü kontrol edin."
        ),
        IssueCategory.FUEL: (
            "Egzozdan duman rengini gözlemleyin; rölantide titreşim ve "
            "gaz tepkisindeki gecikmeye dikkat edin."
        ),
        IssueCategory.BODY: (
            "Panel aralıklarını, boya kalınlığını ve kapı/bagaj "
            "contalarında su sızıntısı izlerini kontrol edin."
        ),
        IssueCategory.OTHER: "Kayıtlarda geçen belirtileri test sürüşünde özellikle arayın.",
    }

    categories = {_category_of(issue) for issue in issues}
    checklist = [by_category[c] for c in IssueCategory if c in categories]

    # Kayıttan bağımsız, kilometre/yaşa bağlı genel maddeler.
    checklist.append("OBD cihazıyla arıza kodu okutun; silinmiş kod olup olmadığını sorun.")
    if mileage_km is not None and mileage_km >= _HIGH_MILEAGE_KM:
        checklist.append(
            f"Kilometre yüksek ({mileage_km:,} km) — triger/kayış ve debriyaj "
            "değişim geçmişini mutlaka sorun.".replace(",", ".")
        )
    if year is not None and (date.today().year - year) >= 12:
        checklist.append(
            "Araç yaşlı — kauçuk parçalar (conta, burç, hortum) ve korozyon "
            "kontrolüne ağırlık verin."
        )
    return checklist


def build_report(
    db: Session,
    brand: str,
    model: str,
    engine_code: str | None = None,
    year: int | None = None,
    mileage_km: int | None = None,
) -> VehicleReport:
    """Satın alma öncesi raporu üretir. Hiçbir dış servise istek atmaz."""
    stmt = select(ChronicIssue).where(
        ChronicIssue.brand.ilike(brand.strip()),
        ChronicIssue.model.ilike(model.strip()),
    )
    if engine_code and engine_code.strip():
        # Motor kodu verildiyse, o motora ait VE motor kodu belirtilmemiş
        # (tüm versiyonlar için geçerli) kayıtlar birlikte döner.
        stmt = stmt.where(
            (ChronicIssue.engine_code.ilike(f"%{engine_code.strip()}%"))
            | (ChronicIssue.engine_code.is_(None))
        )
    if year is not None:
        # Kaydın yıl aralığı araç yılını kapsamalı; aralık belirtilmemiş
        # kayıtlar her yıl için geçerli sayılır.
        stmt = stmt.where(
            (ChronicIssue.year_from.is_(None)) | (ChronicIssue.year_from <= year)
        ).where((ChronicIssue.year_to.is_(None)) | (ChronicIssue.year_to >= year))

    issues = list(db.execute(stmt).scalars().all())

    category_summaries = _build_category_summaries(issues)

    # --- Veri kapsami ---------------------------------------------------
    #
    # Rapor artik puan vermiyor, dolayisiyla "ne kadar bilgiye dayaniyor"
    # sorusunun cevabini acikca vermek zorunda.
    #
    # Motoru belirtilmemis kayitlari AYIRIYORUZ. NHTSA verisinin %77'sinde
    # motor kodu yok ve bunlar sorguda "her motora uyar" sayiliyor; yani
    # kullanici hangi motoru secerse secsin ayni kayitlari goruyordu.
    # Bunlari "senin motorunun sorunu" gibi sunmak yaniltici olur.
    wanted_engine = (engine_code or "").strip().lower()
    engine_specific = 0
    model_wide = 0
    for issue in issues:
        code = (issue.engine_code or "").strip().lower()
        if not code:
            model_wide += 1
        elif wanted_engine and wanted_engine in code:
            engine_specific += 1
        else:
            # Motor kodu var ama sorgudaki motorla eslesmiyor: kullanici
            # motor secmemis demektir, kayit yine model geneline ait sayilir.
            model_wide += 1

    safety_critical_count = sum(
        summary.issue_count
        for summary in category_summaries
        if summary.safety_critical
    )

    top_risks = sorted(
        issues,
        key=lambda i: (-(i.verification_count or 0), i.title),
    )[:5]

    # Muayene istatistikleri. Kronik arıza kaydı olmayan araçlarda BU
    # tek veri kaynağı olabilir -- Türkiye pazarının en çok satan
    # markalarının çoğu ABD'de satılmadığı için NHTSA'da hiç kaydı yok.
    inspection = inspection_lookup(db, brand=brand, model=model, year=year)
    inspection_stats = inspection.stats

    total_verifications = sum(issue.verification_count or 0 for issue in issues)
    if total_verifications >= 50 and len(issues) >= 5:
        data_confidence = "high"
    elif total_verifications >= 10:
        data_confidence = "medium"
    else:
        data_confidence = "low"

    return VehicleReport(
        brand=brand.strip(),
        model=model.strip(),
        engine_code=(engine_code or "").strip() or None,
        year=year,
        mileage_km=mileage_km,
        known_issues=issues,
        category_summaries=category_summaries,
        top_risks=top_risks,
        seller_questions=_seller_questions(issues),
        inspection_checklist=_inspection_checklist(issues, mileage_km, year),
        issue_count=len(issues),
        engine_specific_count=engine_specific,
        model_wide_count=model_wide,
        safety_critical_count=safety_critical_count,
        total_verifications=total_verifications,
        data_confidence=data_confidence,
        inspection_stats=inspection_stats,
        # Atıf YALNIZCA dayanılan veri varsa taşınır: veri yokken lisans
        # metni basmak, olmayan bir kaynağa atıf yapmak olurdu. "Hiçbir
        # sistem ortalamanın üstünde değil" de veriye dayanır, atıf ister.
        inspection_sources=inspection.sources,
        # Kapsam uyarısı da aynı şekilde koşullu: muayene verisi hiç yoksa
        # "motoru kapsamaz" demek anlamsız. Ama veri varken -- sapma olsun
        # olmasın -- şart: aksi hâlde "sorun görünmüyor" motoru da kapsıyor
        # sanılır.
        inspection_uncovered=(
            uncovered_category_labels() if inspection.has_data else []
        ),
        inspection_data_available=inspection.has_data,
    )
