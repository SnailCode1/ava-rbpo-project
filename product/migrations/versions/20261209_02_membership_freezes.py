"""Store membership freeze periods and remaining freeze days."""

import sqlalchemy as sa
from alembic import op

revision = "20261209_02"
down_revision = "20261004_01"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "memberships",
        sa.Column("remaining_freeze_days", sa.Integer(), server_default="0", nullable=False),
    )
    op.execute(
        """
        UPDATE memberships
        SET remaining_freeze_days = membership_plans.freeze_days_limit
        FROM membership_plans
        WHERE memberships.plan_id = membership_plans.id
        """
    )
    op.create_check_constraint(
        op.f("ck_memberships_remaining_freeze_days_nonnegative"),
        "memberships",
        "remaining_freeze_days >= 0",
    )
    op.create_table(
        "membership_freezes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("membership_id", sa.Integer(), nullable=False),
        sa.Column("starts_on", sa.Date(), nullable=False),
        sa.Column("ends_on", sa.Date(), nullable=False),
        sa.CheckConstraint(
            "ends_on > starts_on",
            name=op.f("ck_membership_freezes_valid_date_range"),
        ),
        sa.ForeignKeyConstraint(
            ["membership_id"],
            ["memberships.id"],
            name=op.f("fk_membership_freezes_membership_id_memberships"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_membership_freezes")),
    )
    op.create_index(
        "ix_membership_freezes_membership_dates",
        "membership_freezes",
        ["membership_id", "starts_on", "ends_on"],
    )


def downgrade() -> None:
    op.drop_table("membership_freezes")
    op.drop_constraint(
        op.f("ck_memberships_remaining_freeze_days_nonnegative"), "memberships", type_="check"
    )
    op.drop_column("memberships", "remaining_freeze_days")
