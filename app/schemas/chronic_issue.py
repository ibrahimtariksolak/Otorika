import uuid

from pydantic import BaseModel, ConfigDict

from app.models.chronic_issue import ChronicIssueConfidence, ChronicIssueSourceType


class ChronicIssueRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    brand: str
    model: str
    engine_code: str | None
    year_from: int | None
    year_to: int | None
    title: str
    symptom: str
    probable_cause: str
    # estimated_cost_min_try / estimated_cost_max_try BILEREK disarida
    # (2026-12-26). Kolonlar veritabaninda duruyor ama API vermiyor:
    # olculdu, 8.831 NHTSA kaydinda hic maliyet yok; 285 editoryal kaydin
    # 284'undeki TL araliklari projenin ilk haftalarinda, tarihsiz ve
    # kaynaksiz ("sinirli sayida kullanici raporu") girilmis. TL birkac ayda
    # eskiyor ve kullanici bunu dogrulanmis piyasa fiyati sanir -- "olculmemis
    # sey olculmus gibi sunulmaz" ilkesi. Urunun iddiasi masraf degil, kronik
    # ariza bilgisi. Geri getirilecekse once her araliga tarih + kaynak lazim.
    source_type: ChronicIssueSourceType
    confidence: ChronicIssueConfidence
    verification_count: int


class ChronicIssueSearchResult(BaseModel):
    issue: ChronicIssueRead
    similarity: float | None = None
