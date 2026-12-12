"""add partial unique index for state-level electricity observations

Revision ID: 0002_state_level_unique_index
Revises: 0001_initial_schema
Create Date: 2026-12-12
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0002_state_level_unique_index"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Check for duplicate state-level (district_id IS NULL) rows
    conn = op.get_bind()
    result = conn.execute(
        sa.text(
            """
            SELECT data_source_id, observation_date, metric_name, COUNT(*) AS c
            FROM electricity_observations
            WHERE district_id IS NULL
            GROUP BY data_source_id, observation_date, metric_name
            HAVING COUNT(*) > 1
            LIMIT 20
            """
        )
    )
    dupes = result.fetchall()
    if dupes:
        details = "; ".join(
            f"(data_source_id={r[0]}, observation_date={r[1]}, metric_name={r[2]}, count={r[3]})"
            for r in dupes
        )
        raise RuntimeError(
            "Cannot add partial unique index: duplicate state-level electricity_observations exist. "
            f"Examples: {details}. Resolve duplicates manually before migrating."
        )

    op.create_index(
        "uq_elec_obs_state_unique",
        "electricity_observations",
        ["data_source_id", "observation_date", "metric_name"],
        unique=True,
        postgresql_where=sa.text("district_id IS NULL"),
    )


def downgrade() -> None:
    op.drop_index("uq_elec_obs_state_unique", table_name="electricity_observations")
