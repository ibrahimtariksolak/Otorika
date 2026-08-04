"""'Ben de yaşadım' onay şemaları."""
import uuid

from pydantic import BaseModel, ConfigDict

from app.models.issue_confirmation import ConfirmationVote


class IssueConfirmationCreate(BaseModel):
    vote: ConfirmationVote


class ConfirmationStats(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    chronic_issue_id: uuid.UUID
    experienced_count: int
    not_experienced_count: int

    # Giriş yapmış kullanıcının kendi oyu; giriş yoksa ya da oy vermemişse None.
    # Arayüz butonu "seçili" göstermek için buna bakar.
    my_vote: str | None = None
