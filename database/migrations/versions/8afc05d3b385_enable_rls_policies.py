"""enable_rls_policies

Revision ID: 8afc05d3b385
Revises: c4b9bbd7952e
Create Date: 2026-12-09 04:33:03.992380

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = '8afc05d3b385'
down_revision: Union[str, Sequence[str], None] = 'c4b9bbd7952e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

TENANT_TABLES = (
    "memberships",
    "production_lines",
    "products",
    "shifts",
    "import_batches",
    "production_records",
    "downtime_events",
    "quality_records",
)


def upgrade() -> None:
    """Upgrade schema."""
    for table in (*TENANT_TABLES, "import_errors"):
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")

    tenant_condition = (
        "organization_id = "
        "NULLIF(current_setting('app.current_organization_id', true), '')::uuid"
    )
    for table in TENANT_TABLES:
        op.execute(
            f"""
            CREATE POLICY tenant_isolation_policy ON {table}
            USING ({tenant_condition})
            WITH CHECK ({tenant_condition})
            """
        )

    import_error_condition = """
        EXISTS (
            SELECT 1
            FROM import_batches AS ib
            WHERE ib.id = import_errors.import_batch_id
              AND ib.organization_id =
                  NULLIF(current_setting('app.current_organization_id', true), '')::uuid
        )
    """
    op.execute(
        f"""
        CREATE POLICY tenant_isolation_policy ON import_errors
        USING ({import_error_condition})
        WITH CHECK ({import_error_condition})
        """
    )


def downgrade() -> None:
    """Downgrade schema."""
    for table in (*TENANT_TABLES, "import_errors"):
        op.execute(f"DROP POLICY tenant_isolation_policy ON {table}")

    for table in (*TENANT_TABLES, "import_errors"):
        op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")
