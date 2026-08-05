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
from app.services.embedding_service import get_embedding_provider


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
    provider = get_embedding_provider()
    query_embedding = provider.embed(query_text)

    stmt = select(
        ChronicIssue,
        (1 - ChronicIssue.embedding.cosine_distance(query_embedding)).label("similarity"),
    )
    if brand:
        stmt = stmt.where(ChronicIssue.brand.ilike(f"%{brand}%"))
    if model:
        stmt = stmt.where(ChronicIssue.model.ilike(f"%{model}%"))
    if engine_code:
        stmt = stmt.where(ChronicIssue.engine_code.ilike(f"%{engine_code}%"))

    stmt = stmt.order_by(ChronicIssue.embedding.cosine_distance(query_embedding)).limit(top_k)

    return [(row[0], float(row[1])) for row in db.execute(stmt).all()]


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
    if engine_code:
        stmt = stmt.where(ChronicIssue.engine_code.ilike(f"%{engine_code}%"))
    # Sıralama olmadan sonuç kümesi rastgeleydi: 170 kayıttan hangi 50'sinin
    # döneceği veritabanının insafına kalıyordu. En çok doğrulanmış kayıt en
    # üstte olmalı -- kullanıcı için en bilgilendirici olan o.
    stmt = stmt.order_by(
        ChronicIssue.verification_count.desc(), ChronicIssue.title
    ).limit(max(1, min(limit, MAX_SEARCH_LIMIT)))
    return list(db.execute(stmt).scalars().all())
