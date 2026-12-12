"""Initial NeuroCare-BCI database schema.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-13
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("user_id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("username", sa.String(length=64), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint("role IN ('admin', 'staff', 'technical_operator')", name="ck_users_role"),
        sa.PrimaryKeyConstraint("user_id"),
        sa.UniqueConstraint("username"),
    )
    op.create_index("ix_users_username", "users", ["username"], unique=True)

    op.create_table(
        "patients",
        sa.Column("patient_id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("date_of_birth", sa.Date(), nullable=True),
        sa.Column("gender", sa.String(length=32), nullable=True),
        sa.Column("contact", sa.String(length=32), nullable=False),
        sa.Column("address", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("patient_id"),
    )
    op.create_index("ix_patients_name", "patients", ["name"], unique=False)

    op.create_table(
        "appointments",
        sa.Column("appointment_id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("patient_id", sa.Integer(), nullable=False),
        sa.Column("appointment_date", sa.Date(), nullable=False),
        sa.Column("appointment_time", sa.Time(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint("status IN ('scheduled', 'completed', 'cancelled')", name="ck_appointments_status"),
        sa.ForeignKeyConstraint(["patient_id"], ["patients.patient_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("appointment_id"),
    )
    op.create_index("ix_appointments_patient_id", "appointments", ["patient_id"], unique=False)

    op.create_table(
        "icu_beds",
        sa.Column("bed_id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("bed_number", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("patient_id", sa.Integer(), nullable=True),
        sa.CheckConstraint("status IN ('available', 'occupied', 'maintenance')", name="ck_icu_beds_status"),
        sa.ForeignKeyConstraint(["patient_id"], ["patients.patient_id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("bed_id"),
        sa.UniqueConstraint("bed_number"),
    )
    op.create_index("ix_icu_beds_bed_number", "icu_beds", ["bed_number"], unique=True)
    op.create_index("ix_icu_beds_patient_id", "icu_beds", ["patient_id"], unique=False)

    op.create_table(
        "billing",
        sa.Column("bill_id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("patient_id", sa.Integer(), nullable=False),
        sa.Column("amount", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("payment_status", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint("amount > 0", name="ck_billing_amount_positive"),
        sa.CheckConstraint("payment_status IN ('pending', 'paid', 'cancelled')", name="ck_billing_payment_status"),
        sa.ForeignKeyConstraint(["patient_id"], ["patients.patient_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("bill_id"),
    )
    op.create_index("ix_billing_patient_id", "billing", ["patient_id"], unique=False)

    op.create_table(
        "bci_results",
        sa.Column("result_id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("dataset_id", sa.String(length=128), nullable=False),
        sa.Column("predicted_label", sa.String(length=64), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("processed_by", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["processed_by"], ["users.user_id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("result_id"),
    )
    op.create_index("ix_bci_results_dataset_id", "bci_results", ["dataset_id"], unique=False)
    op.create_index("ix_bci_results_processed_by", "bci_results", ["processed_by"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_bci_results_processed_by", table_name="bci_results")
    op.drop_index("ix_bci_results_dataset_id", table_name="bci_results")
    op.drop_table("bci_results")
    op.drop_index("ix_billing_patient_id", table_name="billing")
    op.drop_table("billing")
    op.drop_index("ix_icu_beds_patient_id", table_name="icu_beds")
    op.drop_index("ix_icu_beds_bed_number", table_name="icu_beds")
    op.drop_table("icu_beds")
    op.drop_index("ix_appointments_patient_id", table_name="appointments")
    op.drop_table("appointments")
    op.drop_index("ix_patients_name", table_name="patients")
    op.drop_table("patients")
    op.drop_index("ix_users_username", table_name="users")
    op.drop_table("users")
