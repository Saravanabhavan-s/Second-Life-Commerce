"""Initial schema — all core tables.

Revision ID: 001
Revises: None
Create Date: 2024-01-01 00:00:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Users table
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("email", sa.String(255), unique=True, nullable=False),
        sa.Column("budget_min", sa.Integer(), nullable=False),
        sa.Column("budget_max", sa.Integer(), nullable=False),
        sa.Column("purchase_history", postgresql.JSON(), nullable=True),
        sa.Column("wishlist", postgresql.JSON(), nullable=True),
        sa.Column("cart_activity", postgresql.JSON(), nullable=True),
        sa.Column("browsing_history", postgresql.JSON(), nullable=True),
        sa.Column("brand_preferences", postgresql.JSON(), nullable=True),
        sa.Column("category_affinities", postgresql.JSON(), nullable=True),
        sa.Column("rating_preferences", postgresql.JSON(), nullable=True),
        sa.Column("quality_preferences", postgresql.JSON(), nullable=True),
        sa.Column("filter_usage_history", postgresql.JSON(), nullable=True),
        sa.Column("saved_products", postgresql.JSON(), nullable=True),
        sa.Column("shared_products", postgresql.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.CheckConstraint("budget_min >= 0", name="ck_users_budget_min"),
        sa.CheckConstraint("budget_max >= 0", name="ck_users_budget_max"),
        sa.CheckConstraint("budget_max >= budget_min", name="ck_users_budget_range"),
    )

    # Products table
    op.create_table(
        "products",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("category", sa.String(50), nullable=False),
        sa.Column("brand", sa.String(100), nullable=False),
        sa.Column("original_price", sa.Integer(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("specifications", postgresql.JSON(), nullable=True),
        sa.Column("image_url", sa.String(500), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.CheckConstraint("original_price >= 0", name="ck_products_original_price"),
    )

    # Return requests table
    op.create_table(
        "return_requests",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=False,
        ),
        sa.Column(
            "product_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("products.id"),
            nullable=False,
        ),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("reason_category", sa.String(50), nullable=False),
        sa.Column("status", sa.String(30), nullable=True),
        sa.Column("media_urls", postgresql.JSON(), nullable=True),
        sa.Column("video_url", sa.String(500), nullable=True),
        sa.Column("quality_score", sa.Float(), nullable=True),
        sa.Column("quality_issues", postgresql.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.CheckConstraint("length(reason) >= 50", name="ck_return_requests_reason_length"),
        sa.CheckConstraint(
            "status IN ('submitted', 'validating_media', 'media_rejected', 'grading', "
            "'graded', 'evaluating', 'evaluated', 'passport_created', 'matched', 'completed', 'processing_error')",
            name="ck_return_requests_status",
        ),
    )

    # Grading results table (unique per return_request_id)
    op.create_table(
        "grading_results",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "return_request_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("return_requests.id"),
            unique=True,
            nullable=False,
        ),
        sa.Column("grade", sa.String(1), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("defects", postgresql.JSON(), nullable=True),
        sa.Column("refurbishment_needed", postgresql.JSON(), nullable=True),
        sa.Column("estimated_refurb_cost", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.CheckConstraint("grade IN ('A', 'B', 'C', 'D')", name="ck_grading_results_grade"),
        sa.CheckConstraint("confidence >= 0 AND confidence <= 1", name="ck_grading_results_confidence"),
        sa.CheckConstraint("estimated_refurb_cost >= 0", name="ck_grading_results_refurb_cost"),
    )

    # CIE decisions table (unique per return_request_id)
    op.create_table(
        "cie_decisions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "return_request_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("return_requests.id"),
            unique=True,
            nullable=False,
        ),
        sa.Column("decision", sa.String(20), nullable=False),
        sa.Column("confidence", sa.Integer(), nullable=False),
        sa.Column("reasoning", postgresql.JSON(), nullable=True),
        sa.Column("expected_recovery", sa.Integer(), nullable=True),
        sa.Column("co2_saved", sa.Float(), nullable=True),
        sa.Column("sustainability_metrics", postgresql.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.CheckConstraint("confidence >= 0 AND confidence <= 100", name="ck_cie_decisions_confidence"),
        sa.CheckConstraint(
            "decision IN ('RESELL', 'REFURBISH_RESELL', 'DONATE', 'RECYCLE')",
            name="ck_cie_decisions_decision",
        ),
        sa.CheckConstraint("expected_recovery >= 0", name="ck_cie_decisions_expected_recovery"),
    )

    # Product passports table (unique per return_request_id)
    op.create_table(
        "product_passports",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "return_request_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("return_requests.id"),
            unique=True,
            nullable=False,
        ),
        sa.Column(
            "product_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("products.id"),
            nullable=True,
        ),
        sa.Column("trust_score", sa.Float(), nullable=False),
        sa.Column("trust_score_breakdown", postgresql.JSON(), nullable=True),
        sa.Column("grade", sa.String(1), nullable=False),
        sa.Column("ai_decision", sa.String(20), nullable=False),
        sa.Column("refurbishment_actions", postgresql.JSON(), nullable=True),
        sa.Column("sustainability_impact", postgresql.JSON(), nullable=True),
        sa.Column("timeline", postgresql.JSON(), nullable=True),
        sa.Column("return_history", postgresql.JSON(), nullable=True),
        sa.Column("inspection_history", postgresql.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.CheckConstraint("trust_score >= 0 AND trust_score <= 100", name="ck_product_passports_trust_score"),
        sa.CheckConstraint("grade IN ('A', 'B', 'C', 'D')", name="ck_product_passports_grade"),
    )

    # Matches table
    op.create_table(
        "matches",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "return_request_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("return_requests.id"),
            nullable=False,
        ),
        sa.Column(
            "customer_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=False,
        ),
        sa.Column("match_score", sa.Float(), nullable=False),
        sa.Column("score_breakdown", postgresql.JSON(), nullable=True),
        sa.Column("match_signals", postgresql.JSON(), nullable=True),
        sa.Column("recommendation", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.CheckConstraint("match_score >= 0 AND match_score <= 100", name="ck_matches_match_score"),
    )

    # Transparency reports table (unique per return_request_id)
    op.create_table(
        "transparency_reports",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "return_request_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("return_requests.id"),
            unique=True,
            nullable=False,
        ),
        sa.Column(
            "product_passport_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("product_passports.id"),
            nullable=True,
        ),
        sa.Column("return_state_gallery", postgresql.JSON(), nullable=True),
        sa.Column("verified_reason", postgresql.JSON(), nullable=True),
        sa.Column("grading_summary", sa.Text(), nullable=True),
        sa.Column("decision_explanation", sa.Text(), nullable=True),
        sa.Column("trust_explainability", postgresql.JSON(), nullable=True),
        sa.Column("buyer_decision_support", postgresql.JSON(), nullable=True),
        sa.Column("download_url", sa.String(500), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
    )


def downgrade() -> None:
    op.drop_table("transparency_reports")
    op.drop_table("matches")
    op.drop_table("product_passports")
    op.drop_table("cie_decisions")
    op.drop_table("grading_results")
    op.drop_table("return_requests")
    op.drop_table("products")
    op.drop_table("users")
