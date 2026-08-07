"""
Kronik Arızalar Veritabanı üzerinde arama ve yazma işlemleri.

find_similar_issues(): pgvector'ın cosine distance operatörü (<=>) ile
kullanıcının arıza tarifine en yakın kronik arıza kayıtlarını bulur.
Bu fonksiyon, hem Modül D'nin kendi arama sayfası hem de diagnosis_service
içindeki RAG akışı tarafından kullanılır — tek bir arama mantığı, iki modülde
tekrar kullanılır.
"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.chronic_issue import ChronicIssue
from app.services.embedding_service import (
    get_embedding_provider,
    semantic_search_available,
)


#: Bu esigin altindaki "benzerlik" gurultudur, sonuc degildir.
#
# Kullanici "sgu" gibi anlamsiz bir metin yazdiginda %2 eslesmeyle bir
# kayit donuyordu. %2, "bu kayit senin tarifinle ilgisiz" demektir; onu
# sonuc diye gostermek kullaniciyi yanlis kayda yonlendirir.
#
# 0.25 muhafazakar bir esik: gercek bir anlamsal eslesme genelde 0.4
# uzerindedir, ama Turkce metinde daha dusuk cikabildigi icin kapiyi
# tamamen kapatmiyoruz.
MIN_SIMILARITY = 0.25


#: İstemcinin "değer yok" niyetini taşıyan ama metin olarak gelen değerler.
#
# `new URLSearchParams({ x: undefined })` sessizce `x=undefined` üretir;
# yani JavaScript'in "değer yok" ifadesi sunucuya "undefined" ADLI bir
# değer olarak gelir. Bu gerçek bir hataya yol açtı: motor kodu opsiyonel
# olduğu hâlde boş bırakıldığında arama `ilike '%undefined%'` yapıp SIFIR
# sonuç döndürüyordu.
#
# İstemci düzeltildi, ama sunucunun buna karşı da dayanıklı olması gerekir:
# hiçbir aracın motor kodu "undefined" ya da "null" değildir, dolayısıyla
# bunları filtre saymak yalnızca sessiz sıfır sonuç üretir.
_EMPTYISH = frozenset({"", "undefined", "null", "none", "nan"})


def _meaningful(value: str | None) -> str | None:
    """Filtre olarak kullanılabilir mi? Değilse None döner."""
    text = (value or "").strip()
    return None if text.lower() in _EMPTYISH else text


def find_similar_issues(
    db: Session,
    query_text: str,
    brand: str | None = None,
    model: str | None = None,
    engine_code: str | None = None,
    top_k: int = 5,
) -> list[tuple[ChronicIssue, float]]:
    """
    Verilen serbest metin tarifine (ör. kullanıcının arıza açıklaması) en
    benzer kronik arıza kayıtlarını döndürür. Sonuç: (kayıt, benzerlik_skoru)
    ikilileri, benzerliğe göre azalan sırada.
    """
    # Stub saglayici SHA-256 ozeti uretiyor; vektorlerin anlamsal karsiligi
    # YOK. Bu durumda rastgele kayit dondurmektense HIC dondurmemek dogru:
    # sahte bir eslesme, kullaniciyi yanlis ariza kaydina yonlendirir ve
    # teshis akisinda LLM'e uydurma baglam besler.
    if not semantic_search_available():
        return []

    provider = get_embedding_provider()
    query_embedding = provider.embed(query_text)

    stmt = select(
        ChronicIssue,
        (1 - ChronicIssue.embedding.cosine_distance(query_embedding)).label("similarity"),
    )
    # Bkz. _meaningful: "undefined"/"null" gibi metinler filtre sayilmaz.
    brand = _meaningful(brand)
    model = _meaningful(model)
    engine_code = _meaningful(engine_code)
    if brand:
        stmt = stmt.where(ChronicIssue.brand.ilike(f"%{brand}%"))
    if model:
        stmt = stmt.where(ChronicIssue.model.ilike(f"%{model}%"))
    if engine_code:
        stmt = stmt.where(ChronicIssue.engine_code.ilike(f"%{engine_code}%"))

    # top_k'dan FAZLA çekiyoruz: aşağıdaki tekilleştirme sonuç sayısını
    # düşürebilir ve kullanıcıya 5 yerine 2 kayıt göstermek istemiyoruz.
    stmt = stmt.order_by(ChronicIssue.embedding.cosine_distance(query_embedding)).limit(
        top_k * _DEDUP_FETCH_FACTOR
    )

    # Embedding'i olmayan kayıtları ELE. `embedding` nullable olduğu için
    # (ör. elle girilen kayıtlarda üretilmemiş olabilir) cosine_distance
    # NULL döner ve float(None) tüm aramayı çökertirdi -- tek bir eksik
    # embedding, herkesin aramasını bozardı.
    stmt = stmt.where(ChronicIssue.embedding.isnot(None))

    # Esik altindaki eslesmeler ELENIR -- bkz. MIN_SIMILARITY.
    rows = [
        (row[0], float(row[1]))
        for row in db.execute(stmt).all()
        if row[1] is not None and float(row[1]) >= MIN_SIMILARITY
    ]
    return _deduplicate(rows, model=model)[:top_k]


#: Tekilleştirme sonucu eleme yapabildiği için havuzu bu katsayıyla büyütüp
#: çekiyoruz. 4 deneysel bir denge: yeterince yedek bırakır ama sorguyu
#: gereksiz büyütmez.
_DEDUP_FETCH_FACTOR = 4


#: Türkçe büyük/küçük harf eşlemesi.
#
# Python'un `casefold()`'u Türkçe'yi bilmez: "İ".casefold() -> "i̇" (i +
# birleşen nokta), "I".casefold() -> "i". Yani "TRİGER" ile "Triger" farklı
# anahtar üretir ve tekilleştirme sessizce başarısız olur. Türkçe içerikli
# bir uygulamada bu, gözden kaçması en kolay hatalardan.
_TR_LOWER = str.maketrans({"İ": "i", "I": "ı", "Ş": "ş", "Ğ": "ğ", "Ü": "ü",
                           "Ö": "ö", "Ç": "ç"})


def _tr_normalize(text: str) -> str:
    """Türkçe duyarlı küçültme + boşluk sadeleştirme."""
    return " ".join((text or "").translate(_TR_LOWER).lower().split())


def _dedup_key(issue: ChronicIssue) -> tuple[str, str]:
    """
    İki kaydı "aynı bilgi" sayan anahtar: başlık + motor kodu.

    Model ADI kasıtlı olarak DIŞARIDA. Aynı motoru paylaşan model
    varyantları (C4 / C4 Cactus, 308 / 308 SW) için editoryal seed aynı
    arızayı ayrı kayıtlar hâlinde tutar; kullanıcı arattığında bu, birbirinin
    kopyası iki kart olarak görünür.
    """
    return (_tr_normalize(issue.title), _tr_normalize(issue.engine_code or ""))


def _deduplicate(
    rows: list[tuple[ChronicIssue, float]], model: str | None
) -> list[tuple[ChronicIssue, float]]:
    """
    Aynı arızayı anlatan kayıtlardan yalnızca birini bırakır.

    Sorun şuradan çıkıyordu: model araması `ilike '%C4%'` olduğu için
    kullanıcı "C4" yazınca "C4 Cactus" da eşleşiyor. İki kayıt aynı motoru
    ve aynı arıza metnini taşıdığı için ekranda birbirinin aynı iki kart
    çıkıyordu.

    Hangi kaydın kalacağı önemli: kullanıcının yazdığı modele TAM uyan
    kayıt tercih edilir. "C4" arayan kullanıcıya "C4 Cactus" kaydını
    göstermek, bilgi aynı olsa bile yanlış araca bakıyormuş hissi verir.
    """
    wanted = _tr_normalize(model or "")

    def exactness(issue: ChronicIssue) -> int:
        name = _tr_normalize(issue.model or "")
        if not wanted:
            return 0
        if name == wanted:
            return 2  # tam eşleşme
        if name.startswith(wanted):
            return 1  # "C4" -> "C4 Cactus"
        return 0

    best: dict[tuple[str, str], tuple[ChronicIssue, float]] = {}
    order: list[tuple[str, str]] = []

    for issue, similarity in rows:
        key = _dedup_key(issue)
        if key not in best:
            best[key] = (issue, similarity)
            order.append(key)
            continue
        current_issue, current_similarity = best[key]
        # Önce model uyumu, eşitlikte benzerlik skoru.
        challenger = (exactness(issue), similarity)
        incumbent = (exactness(current_issue), current_similarity)
        if challenger > incumbent:
            best[key] = (issue, similarity)

    return [best[key] for key in order]


#: Arama sonucu üst sınırı.
#
# NHTSA hattı devreye girdikten sonra tek bir marka 1.400'den fazla kayıt
# taşıyabiliyor (Ford: 1.427) ve tek marka+model araması 170 kayıt
# dönebiliyor. Limitsiz sorgu hem yanıtı şişiriyor hem mobil tarafta tüm
# sonuçları tek listede çizmeye çalışırken donmaya yol açıyordu.
#
# 50 bilinçli bir seçim: kullanıcı zaten ilk birkaç kayda bakar, ama
# "sadece 5 tane var" izlenimi de vermemeli.
DEFAULT_SEARCH_LIMIT = 50
MAX_SEARCH_LIMIT = 200


def search_by_vehicle(
    db: Session,
    brand: str,
    model: str,
    engine_code: str | None = None,
    limit: int = DEFAULT_SEARCH_LIMIT,
) -> list[ChronicIssue]:
    """Modül D'nin 'marka/model ara' sayfası için: embedding'siz, doğrudan filtre araması."""
    stmt = select(ChronicIssue).where(
        ChronicIssue.brand.ilike(f"%{brand}%"), ChronicIssue.model.ilike(f"%{model}%")
    )
    engine = _meaningful(engine_code)
    if engine:
        # MOTOR KODU OLMAYAN KAYIT ELENMEZ -- ve bu, sessizce veri gizleyen
        # bir hatanın düzeltmesi.
        #
        # Kayıtların motor kodu iki sebeple boş olabilir:
        #   1. Arıza modelin TAMAMINI ilgilendirir (gövde korozyonu, elektrik
        #      tesisatı, direksiyon kutusu) -- motora bağlı değildir.
        #   2. Kaynak motor bilgisi vermez. NHTSA şikayetlerinin %78'i böyle.
        #
        # Katı `ilike` bunların hepsini siliyordu. Sonuç: kullanıcı ağaçtan
        # "1.5 TDCi" seçince Ford Focus'un 75 kaydından 1'ini görüyordu.
        # Ağaçtaki motor adları Türkiye pazarına göre (1.5 TDCi, 2.0 TDI),
        # veritabanındaki NHTSA kayıtlarında ise ABD donanım adları var
        # (SD, SPORT, HYBRID) -- ikisi asla eşleşmiyor.
        #
        # Rapor akışı (vehicle_report_service) bu VEYA mantığını zaten
        # kullanıyordu; iki ekran aynı soruya farklı cevap veriyordu.
        stmt = stmt.where(
            ChronicIssue.engine_code.ilike(f"%{engine}%")
            | ChronicIssue.engine_code.is_(None)
        )
    # Sıralama olmadan sonuç kümesi rastgeleydi: 170 kayıttan hangi 50'sinin
    # döneceği veritabanının insafına kalıyordu. En çok doğrulanmış kayıt en
    # üstte olmalı -- kullanıcı için en bilgilendirici olan o.
    #
    # Motor seçilmişse o motora ÖZEL kayıtlar önce gelir: kullanıcı motorunu
    # bilerek seçti, ona en yakın bilgi üstte olmalı. Modelin tamamına ait
    # kayıtlar hemen ardından gelir -- elenmezler, sadece sonra gelirler.
    order = []
    if engine:
        order.append(ChronicIssue.engine_code.is_(None))  # False (0) önce gelir
    order += [ChronicIssue.verification_count.desc(), ChronicIssue.title]
    stmt = stmt.order_by(*order).limit(max(1, min(limit, MAX_SEARCH_LIMIT)))
    return list(db.execute(stmt).scalars().all())
