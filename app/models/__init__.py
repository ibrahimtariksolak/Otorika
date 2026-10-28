"""
Tüm SQLAlchemy modellerini tek noktadan import eder — Alembic autogenerate ve
Base.metadata.create_all() için tüm modellerin bu modül import edildiğinde
tanımlanmış olması gerekir.
"""
from app.models.chronic_issue import ChronicIssue, ChronicIssueReport  # noqa: F401
from app.models.health_passport import HealthPassport  # noqa: F401
from app.models.inspection_stat import InspectionStat  # noqa: F401
from app.models.issue_confirmation import IssueConfirmation  # noqa: F401
from app.models.maintenance import MaintenanceRecord, ReportQuery  # noqa: F401
from app.models.news import NewsItem  # noqa: F401
from app.models.service_provider import Appointment, ServiceProvider  # noqa: F401
from app.models.user import User  # noqa: F401
from app.models.diagnosis import DiagnosisRequest  # noqa: F401
from app.models.vehicle import Vehicle  # noqa: F401
