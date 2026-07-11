"""
Modül C — Araç Sağlık Pasaportu skorlama mantığı.

100 puandan başlar; tamamlanmış her teşhis kaydı ve kronik arıza uyarısı
puanı aciliyet seviyesine göre düşürür. Basit, açıklanabilir bir kural
tabanlı model — gerçek üründe bakım geçmişi ağırlığı ve zamana göre azalan
etki (recency weighting) eklenmelidir.
"""
from sqlalchemy.orm import Session

from app.models.health_passport import HealthPassport
from app.models.valuation import DiagnosisRequest, DiagnosisStatus

_URGENCY_PENALTY = {"low": 2, "medium": 5, "high": 10, "critical": 20}


def recalculate_score(db: Session, vehicle_id) -> int:
    passport = db.query(HealthPassport).filter(HealthPassport.vehicle_id == vehicle_id).first()
    if passport is None:
        return 100

    completed_diagnoses = (
        db.query(DiagnosisRequest)
        .filter(
            DiagnosisRequest.vehicle_id == vehicle_id,
            DiagnosisRequest.status == DiagnosisStatus.COMPLETED,
        )
        .all()
    )

    score = 100
    for diagnosis in completed_diagnoses:
        score -= _URGENCY_PENALTY.get(diagnosis.urgency_level or "low", 2)

    score = max(score, 0)
    passport.score = score
    db.add(passport)
    db.flush()
    return score
