"""initial schema

Revision ID: 0001
Revises:
Create Date: 2026-07-10

Not: Bu migration elle yazilmistir (pgvector eklentisi gerektiren autogenerate
akisi icin sandbox'ta calisan bir Postgres+pgvector instance'i yoktu).
Gercek gelistirme ortaminda `alembic revision --autogenerate` ile
dogrulanmasi onerilir.
"""
from typing import Sequence, Union

import pgvector.sqlalchemy
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

EMBEDDING_DIM = 512  # Voyage AI voyage-3-lite


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute('CREATE EXTENSION IF NOT EXISTS "uuid-ossp"')

    # create_type=False: tipi asagida .create(checkfirst=True) ile elle
    # olusturuyoruz; bu bayrak olmadan SQLAlchemy, create_table sirasinda
    # ayni tipi tekrar olusturmaya calisip "already exists" hatasi verir.
    user_role = postgresql.ENUM(
        "owner", "service_provider", "admin", name="user_role", create_type=False
    )
    user_role.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("email", sa.String(255), nullable=False, unique=True),
        sa.Column("full_name", sa.String(255), nullable=False),
        sa.Column("hashed_password", sa.String(255), nullable=False),
        sa.Column("role", user_role, nullable=False, server_default="owner"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_users_email", "users", ["email"])

    op.create_table(
        "vehicles",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("owner_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("plate", sa.String(20), nullable=True),
        sa.Column("vin", sa.String(32), nullable=True, unique=True),
        sa.Column("brand", sa.String(100), nullable=False),
        sa.Column("model", sa.String(100), nullable=False),
        sa.Column("engine_code", sa.String(50), nullable=True),
        sa.Column("year", sa.Integer, nullable=False),
        sa.Column("mileage_km", sa.Integer, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_vehicles_owner_id", "vehicles", ["owner_id"])
    op.create_index("ix_vehicles_plate", "vehicles", ["plate"])
    op.create_index("ix_vehicles_vin", "vehicles", ["vin"])
    op.create_index("ix_vehicles_engine_code", "vehicles", ["engine_code"])

    op.create_table(
        "health_passports",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("vehicle_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("vehicles.id"), nullable=False, unique=True),
        sa.Column("score", sa.Integer, server_default="100"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    source_type_enum = postgresql.ENUM(
        "editorial", "community", name="chronic_issue_source_type", create_type=False
    )
    confidence_enum = postgresql.ENUM(
        "low", "medium", "high", name="chronic_issue_confidence", create_type=False
    )
    source_type_enum.create(op.get_bind(), checkfirst=True)
    confidence_enum.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "chronic_issues",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("brand", sa.String(100), nullable=False),
        sa.Column("model", sa.String(100), nullable=False),
        sa.Column("engine_code", sa.String(50), nullable=True),
        sa.Column("year_from", sa.Integer, nullable=True),
        sa.Column("year_to", sa.Integer, nullable=True),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("symptom", sa.Text, nullable=False),
        sa.Column("probable_cause", sa.Text, nullable=False),
        sa.Column("estimated_cost_min_try", sa.Numeric(10, 2), nullable=True),
        sa.Column("estimated_cost_max_try", sa.Numeric(10, 2), nullable=True),
        sa.Column("source_type", source_type_enum, nullable=False),
        sa.Column("source_note", sa.Text, nullable=True),
        sa.Column("confidence", confidence_enum, server_default="medium"),
        sa.Column("verification_count", sa.Integer, server_default="0"),
        sa.Column("embedding", pgvector.sqlalchemy.Vector(EMBEDDING_DIM), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_chronic_issues_brand", "chronic_issues", ["brand"])
    op.create_index("ix_chronic_issues_model", "chronic_issues", ["model"])
    op.create_index("ix_chronic_issues_engine_code", "chronic_issues", ["engine_code"])
    op.execute(
        "CREATE INDEX ix_chronic_issues_embedding ON chronic_issues "
        "USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100)"
    )

    op.create_table(
        "chronic_issue_reports",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("chronic_issue_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("chronic_issues.id"), nullable=True),
        sa.Column("reporter_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("brand", sa.String(100), nullable=False),
        sa.Column("model", sa.String(100), nullable=False),
        sa.Column("engine_code", sa.String(50), nullable=True),
        sa.Column("description", sa.Text, nullable=False),
        sa.Column("is_moderated", sa.Boolean, server_default=sa.false()),
        sa.Column("is_approved", sa.Boolean, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    diagnosis_input_type = postgresql.ENUM(
        "text", "audio", "image", name="diagnosis_input_type", create_type=False
    )
    diagnosis_status = postgresql.ENUM(
        "pending", "completed", "failed", name="diagnosis_status", create_type=False
    )
    diagnosis_input_type.create(op.get_bind(), checkfirst=True)
    diagnosis_status.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "diagnosis_requests",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("vehicle_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("vehicles.id"), nullable=False),
        sa.Column("input_type", diagnosis_input_type, server_default="text"),
        sa.Column("user_description", sa.Text, nullable=False),
        sa.Column("matched_chronic_issue_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("chronic_issues.id"), nullable=True),
        sa.Column("llm_diagnosis", sa.Text, nullable=True),
        sa.Column("llm_raw_response", postgresql.JSONB, nullable=True),
        sa.Column("estimated_cost_min_try", sa.Numeric(10, 2), nullable=True),
        sa.Column("estimated_cost_max_try", sa.Numeric(10, 2), nullable=True),
        sa.Column("urgency_level", sa.String(50), nullable=True),
        sa.Column("status", diagnosis_status, server_default="pending"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_diagnosis_requests_vehicle_id", "diagnosis_requests", ["vehicle_id"])

    op.create_table(
        "service_providers",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("city", sa.String(100), nullable=False),
        sa.Column("address", sa.String(500), nullable=True),
        sa.Column("latitude", sa.Float, nullable=True),
        sa.Column("longitude", sa.Float, nullable=True),
        sa.Column("specialty", sa.String(255), nullable=True),
        sa.Column("rating", sa.Float, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_service_providers_city", "service_providers", ["city"])

    appointment_status = postgresql.ENUM(
        "requested",
        "confirmed",
        "completed",
        "cancelled",
        name="appointment_status",
        create_type=False,
    )
    appointment_status.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "appointments",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("diagnosis_request_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("diagnosis_requests.id"), nullable=True),
        sa.Column("service_provider_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("service_providers.id"), nullable=False),
        sa.Column("requested_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", appointment_status, server_default="requested"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "listings",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("vehicle_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("vehicles.id"), nullable=True),
        sa.Column("brand", sa.String(100), nullable=False),
        sa.Column("model", sa.String(100), nullable=False),
        sa.Column("year", sa.Integer, nullable=False),
        sa.Column("mileage_km", sa.Integer, nullable=False),
        sa.Column("asking_price_try", sa.Numeric(12, 2), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "valuation_reports",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("listing_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("listings.id"), nullable=False),
        sa.Column("predicted_price_try", sa.Numeric(12, 2), nullable=False),
        sa.Column("price_deviation_pct", sa.Numeric(6, 2), nullable=True),
        sa.Column("risk_score", sa.Integer, server_default="0"),
        sa.Column("chronic_issue_warning", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_valuation_reports_listing_id", "valuation_reports", ["listing_id"])


def downgrade() -> None:
    op.drop_table("valuation_reports")
    op.drop_table("listings")
    op.drop_table("appointments")
    op.drop_table("service_providers")
    op.drop_table("diagnosis_requests")
    op.drop_table("chronic_issue_reports")
    op.drop_table("chronic_issues")
    op.drop_table("health_passports")
    op.drop_table("vehicles")
    op.drop_table("users")

    op.execute("DROP TYPE IF EXISTS appointment_status")
    op.execute("DROP TYPE IF EXISTS diagnosis_status")
    op.execute("DROP TYPE IF EXISTS diagnosis_input_type")
    op.execute("DROP TYPE IF EXISTS chronic_issue_confidence")
    op.execute("DROP TYPE IF EXISTS chronic_issue_source_type")
    op.execute("DROP TYPE IF EXISTS user_role")
