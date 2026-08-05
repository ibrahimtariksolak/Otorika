"""
Satın alma öncesi araç raporu — tamamen deterministik, LLM çağrısı YOK.

Neden LLM yok: bu rapor rakip uygulamaların vitrin ekranının karşılığı ve her
açılışta yeniden üretiliyor. LLM'e bağlamak (a) her sorguda para harcamak,
(b) aynı araç için farklı cevaplar üretmek, (c) kaynağı gösterilemeyen
iddialar ortaya atmak demekti. Bunun yerine rapordaki her cümle mevcut
`chronic_issues` kayıtlarından türetiliyor -- yani her ifadenin arkasında
`verification_count` ve `source_note` ile izlenebilir bir kayıt var.

Rapor altı bölümden oluşur:
  1. known_issues        -> eşleşen kronik arıza kayıtları
  2. category_scores     -> motor/şanzıman/elektrik... kırılımlı risk skoru
  3. top_risks           -> en çok doğrulanmış 5 kayıt, aciliyet sırasıyla
  4. seller_questions    -> kayıtlardan üretilmiş, satıcıya sorulacak sorular
  5. inspection_checklist-> muayenede bakılacak maddeler
  6. verdict             -> tek cümlelik karar + gerekçe

Kilometre ve model yılı, kaydın "bu araca ne kadar uyduğunu" belirler:
yüksek km ve yaş, aynı kaydı daha yüksek riskli yapar (bkz. _issue_weight).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.chronic_issue import ChronicIssue
from app.services.issue_category import (
    CATEGORY_LABELS_TR,
    IssueCategory,
    categorize,
)

# Güven seviyesi, kaydın skora katkısını doğrudan ölçekler. Düşük güvenli
# (az doğrulanmış) bir kayıt, yüksek güvenli bir kayıt kadar ağır basmamalı.
_CONFIDENCE_WEIGHT = {"high": 1.0, "medium": 0.65, "low": 0.35}

# Bir kategori için tek kayıtta düşülebilecek azami puan. Kategori skoru
# 100'den başlar ve kayıtların ağırlıklı toplamı kadar düşer.
_MAX_PENALTY_PER_ISSUE = 22.0

# Yüksek kilometre eşiği: bu değerin üstünde aşınmaya bağlı arızaların
# gerçekleşme olasılığı belirgin artar, kayıtlar daha ağır sayılır.
_HIGH_MILEAGE_KM = 150_000
_VERY_HIGH_MILEAGE_KM = 250_000

# --------------------------------------------------------------------------
# Ciddiyet ağırlığı: her kronik arıza eşit değildir
# --------------------------------------------------------------------------
#
# Eskiden her kayıt aynı puanı düşürüyordu; bu, torpido gıcırtısı ile
# şanzıman patlamasını eşitliyordu. Ciddiyet iki bileşenden hesaplanır:
#
#   M (maliyet)  -> tahmini onarım tutarı
#   G (güvenlik) -> arızanın sürüş güvenliğine etkisi
#
# Güvenlik etkisi kategoriden türetilir: fren/direksiyon/süspansiyon
# arızası yolda kalma değil kaza riskidir; multimedya donması değildir.
_SAFETY_WEIGHT: dict[IssueCategory, float] = {
    IssueCategory.BRAKES: 1.5,
    IssueCategory.SUSPENSION: 1.35,  # direksiyon da bu kategoride
    IssueCategory.ENGINE: 1.15,
    IssueCategory.TRANSMISSION: 1.15,
    IssueCategory.FUEL: 1.0,
    IssueCategory.ELECTRICAL: 0.9,
    IssueCategory.BODY: 0.7,
    IssueCategory.OTHER: 0.9,
}

# Maliyet eşikleri (TL). Onarımı 5.000 TL olan bir arıza ile 60.000 TL
# olan aynı ağırlıkta değerlendirilmemeli.
_COST_TIERS: tuple[tuple[float, float], ...] = (
    (10_000, 0.7),   # ucuz onarım
    (30_000, 1.0),   # orta
    (60_000, 1.35),  # pahalı
)
_COST_WEIGHT_MAX = 1.6


def _cost_weight(issue: ChronicIssue) -> float:
    """
    Onarım maliyetine göre ağırlık.

    Maliyet bilinmiyorsa (None) 1.0 döner -- bilinmeyeni "pahalı" varsayıp
    skoru düşürmek, veri eksikliğini araç aleyhine yorumlamak olurdu.

    Garanti kapsamında ücretsiz onarılan arızalarda maliyet 0'dır.
    Bu, arızanın önemsiz olduğu anlamına GELMEZ -- güvenlik etkisi ayrıca
    hesaplanır -- ama cebe etkisi olmadığı için maliyet çarpanı düşüktür.
    """
    cost = issue.estimated_cost_max_try
    if cost is None:
        return 1.0
    cost = float(cost)
    if cost <= 0:
        return 0.75
    for threshold, weight in _COST_TIERS:
        if cost <= threshold:
            return weight
    return _COST_WEIGHT_MAX


def _severity_weight(issue: ChronicIssue, category: IssueCategory) -> float:
    """Maliyet ve güvenlik etkisinin birleşik ciddiyet çarpanı."""
    return _cost_weight(issue) * _SAFETY_WEIGHT.get(category, 1.0)


@dataclass
class CategoryScore:
    category: IssueCategory
    label: str
    # None = bu sistemde veritabanında kayıt YOK. 100 ile karıştırılmamalı:
    # 100 "tarandı, temiz çıktı" demek olurdu; None "hakkında bilgimiz yok".
    score: int | None
    issue_count: int


@dataclass
class VehicleReport:
    brand: str
    model: str
    engine_code: str | None
    year: int | None
    mileage_km: int | None

    overall_score: int
    verdict: str
    verdict_reason: str

    known_issues: list[ChronicIssue] = field(default_factory=list)
    category_scores: list[CategoryScore] = field(default_factory=list)
    top_risks: list[ChronicIssue] = field(default_factory=list)
    seller_questions: list[str] = field(default_factory=list)
    inspection_checklist: list[str] = field(default_factory=list)

    # Rapor kalitesini kullanıcıya dürüstçe bildirmek için: kaç kayda
    # dayanıyor ve bunların kaçı doğrulanmış. Veri azsa arayüz bunu söylemeli.
    total_verifications: int = 0
    data_confidence: str = "low"


def _mileage_factor(mileage_km: int | None) -> float:
    """Yüksek kilometre, aşınmaya bağlı kayıtların ağırlığını artırır."""
    if mileage_km is None:
        return 1.0
    if mileage_km >= _VERY_HIGH_MILEAGE_KM:
        return 1.35
    if mileage_km >= _HIGH_MILEAGE_KM:
        return 1.15
    return 1.0


def _age_factor(year: int | None) -> float:
    """Araç yaşı arttıkça elektrik/conta kaynaklı arıza olasılığı artar."""
    if year is None:
        return 1.0
    age = date.today().year - year
    if age >= 15:
        return 1.25
    if age >= 8:
        return 1.1
    return 1.0


def _issue_weight(issue: ChronicIssue, mileage_km: int | None, year: int | None) -> float:
    """
    Bir kaydın skora katkı ağırlığı.

    Üç çarpan: kaydın güven seviyesi, aracın kilometresi ve yaşı. Doğrulama
    sayısı da hafifçe etki eder ama logaritmik değil, tavanlı bir katkıyla --
    500 şikayetli bir kayıt, 20 şikayetlilinin 25 katı ağır olmamalı.
    """
    confidence = _CONFIDENCE_WEIGHT.get(
        issue.confidence.value if hasattr(issue.confidence, "value") else str(issue.confidence),
        0.5,
    )
    verification_bonus = min((issue.verification_count or 0) / 40.0, 0.5)
    return (confidence + verification_bonus) * _mileage_factor(mileage_km) * _age_factor(year)


def _category_of(issue: ChronicIssue) -> IssueCategory:
    return categorize(
        title=issue.title,
        symptom=issue.symptom or "",
        probable_cause=issue.probable_cause or "",
        source_note=issue.source_note,
    )


def _build_category_scores(
    issues: list[ChronicIssue], mileage_km: int | None, year: int | None
) -> list[CategoryScore]:
    """
    Her kategori için 0-100 arası bir skor.

    ÖNEMLİ: Kaydı olmayan kategorinin skoru `None`'dır, 100 DEĞİL.

    Eskiden kayıtsız kategoriler 100 puanla listeleniyordu ve arayüzde
    dolu yeşil çubuk olarak görünüyordu. Bu yanlıştı: "veritabanımızda
    kayıt yok" ile "bu sistemde sorun yok" aynı şey değil. Veri
    eksikliğini aracın lehine yorumlamak, raporun geri kalanındaki
    dürüstlük iddiasını çürütüyordu -- özellikle veritabanının henüz
    dolmadığı markalarda araç olduğundan iyi görünüyordu.

    Kategori listede kalmaya devam eder (kullanıcı hangi sistemlerin
    tarandığını görmeli) ama nötr "kayıt yok" durumuyla.
    """
    penalties: dict[IssueCategory, float] = {}
    counts: dict[IssueCategory, int] = {}

    for issue in issues:
        category = _category_of(issue)
        # Puan kesintisi üç şeyin çarpımı: kaydın güvenilirliği (_issue_weight),
        # arızanın ciddiyeti (maliyet x güvenlik) ve taban kesinti.
        # Ciddiyet çarpanı olmadan torpido gıcırtısı ile şanzıman patlaması
        # aynı puanı düşürüyordu.
        weight = _issue_weight(issue, mileage_km, year) * _severity_weight(issue, category)
        penalties[category] = penalties.get(category, 0.0) + weight * _MAX_PENALTY_PER_ISSUE
        counts[category] = counts.get(category, 0) + 1

    scores: list[CategoryScore] = []
    for category in IssueCategory:
        if category is IssueCategory.OTHER and category not in counts:
            continue  # kaydı yoksa "Diğer" kovasını hiç gösterme
        count = counts.get(category, 0)
        if count == 0:
            # Kayıt yok -> skor da yok. Bkz. yukarıdaki açıklama.
            score: int | None = None
        else:
            penalty = penalties.get(category, 0.0)
            score = int(round(max(0.0, 100.0 - penalty)))
        scores.append(
            CategoryScore(
                category=category,
                label=CATEGORY_LABELS_TR[category],
                score=score,
                issue_count=count,
            )
        )

    # En riskli kategori en üstte, kayıtsız olanlar en sonda: skoru olmayan
    # kategoriyi listenin başına koymak, "en riskli" izlenimi verirdi.
    scores.sort(key=lambda item: (item.score is None, item.score or 0, -item.issue_count))
    return scores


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


def _verdict(overall_score: int, issue_count: int) -> tuple[str, str]:
    """Tek cümlelik karar + gerekçe."""
    if issue_count == 0:
        return (
            "veri_yok",
            "Bu araç için veritabanımızda kayıtlı kronik arıza bulunamadı. "
            "Bu, aracın sorunsuz olduğu anlamına gelmez — yalnızca elimizde "
            "kayıt olmadığını gösterir. Yetkili serviste ekspertiz yaptırın.",
        )
    if overall_score >= 75:
        return (
            "alinabilir",
            "Bilinen kronik arıza sayısı sınırlı. Yine de aşağıdaki kontrol "
            "listesini uygulayıp ekspertiz yaptırmadan karar vermeyin.",
        )
    if overall_score >= 50:
        return (
            "pazarlikla_alinir",
            "Bu araç/motor grubunda bilinen kronik arızalar var. Onarım "
            "maliyetlerini pazarlık payı olarak kullanabilirsiniz; alım öncesi "
            "ilgili sistemleri mutlaka kontrol ettirin.",
        )
    return (
        "dikkatli_olun",
        "Bu araç/motor grubunda yaygın ve maliyetli kronik arıza kayıtları var. "
        "Servis geçmişi eksiksiz belgelenmiyorsa uzak durmanız önerilir.",
    )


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

    category_scores = _build_category_scores(issues, mileage_km, year)

    # Genel skor: SADECE kayıt bulunan kategorilerin ortalaması. Kaydı
    # olmayan kategorileri ortalamaya katmak skoru yapay olarak yukarı
    # çekerdi -- 8 kategoriden 1'i sorunluysa ortalama 88 çıkardı.
    #
    # Hiç kayıt yoksa 100 döner AMA bu "araç temiz" demek değildir; o
    # durumda verdict "veri_yok" olur ve arayüz skoru hiç göstermez.
    # API tüketicisi de skora değil verdict'e bakmalı: `veri_yok` iken
    # overall_score anlamsızdır.
    scored = [c for c in category_scores if c.issue_count > 0]
    overall_score = (
        int(round(sum(c.score for c in scored) / len(scored))) if scored else 100
    )

    top_risks = sorted(
        issues,
        key=lambda i: (-(i.verification_count or 0), i.title),
    )[:5]

    total_verifications = sum(issue.verification_count or 0 for issue in issues)
    if total_verifications >= 50 and len(issues) >= 5:
        data_confidence = "high"
    elif total_verifications >= 10:
        data_confidence = "medium"
    else:
        data_confidence = "low"

    verdict, verdict_reason = _verdict(overall_score, len(issues))

    return VehicleReport(
        brand=brand.strip(),
        model=model.strip(),
        engine_code=(engine_code or "").strip() or None,
        year=year,
        mileage_km=mileage_km,
        overall_score=overall_score,
        verdict=verdict,
        verdict_reason=verdict_reason,
        known_issues=issues,
        category_scores=category_scores,
        top_risks=top_risks,
        seller_questions=_seller_questions(issues),
        inspection_checklist=_inspection_checklist(issues, mileage_km, year),
        total_verifications=total_verifications,
        data_confidence=data_confidence,
    )
