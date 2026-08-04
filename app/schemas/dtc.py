"""OBD-II arıza kodu (DTC) şemaları."""
from pydantic import BaseModel, ConfigDict

from app.schemas.chronic_issue import ChronicIssueSearchResult


class DtcLookupResult(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    code: str
    system: str  # P | B | C | U
    system_label: str
    is_generic: bool
    subsystem_label: str

    title: str
    description: str
    urgency: str  # low | medium | high
    category: str

    # Kod sözlükte birebir var mı, yoksa yapısal olarak mı çözüldü.
    # Arayüz bunu göstererek "bilinen kod" ile "tahmin"i ayırt eder --
    # kullanıcıya yapısal bir çıkarımı kesin bilgi gibi sunmamak için.
    is_known: bool
    common_causes: list[str]

    related_issues: list[ChronicIssueSearchResult] = []
