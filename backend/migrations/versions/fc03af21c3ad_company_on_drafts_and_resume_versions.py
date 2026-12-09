"""company on drafts and resume versions

Revision ID: fc03af21c3ad
Revises: 3dae9f8f693f
Create Date: 2026-12-09 12:34:35.267248

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'fc03af21c3ad'
down_revision: Union[str, Sequence[str], None] = '3dae9f8f693f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

OLD_COLUMNS = ['profile_id', 'job_title', 'version']
# The initial schema left this constraint unnamed. Postgres named it itself; on SQLite,
# batch mode names reflected constraints with this convention so they can be dropped.
NAMING = {"uq": "uq_%(table_name)s_%(column_0_N_name)s"}


def _old_constraint_name() -> str:
    if op.get_bind().dialect.name == "postgresql":
        return "resumes_profile_id_job_title_version_key"
    return "uq_resumes_profile_id_job_title_version"


def upgrade() -> None:
    """Upgrade schema."""
    with op.batch_alter_table('drafts', schema=None) as batch_op:
        batch_op.add_column(sa.Column('company', sa.String(length=255), server_default='', nullable=False))

    with op.batch_alter_table('resumes', schema=None, naming_convention=NAMING) as batch_op:
        batch_op.add_column(sa.Column('company', sa.String(length=255), server_default='', nullable=False))
        batch_op.drop_constraint(_old_constraint_name(), type_='unique')
        batch_op.create_unique_constraint('uq_resumes_version', ['profile_id', 'job_title', 'company', 'version'])


def downgrade() -> None:
    """Downgrade schema.

    Fails if two companies share a role title and version number, since the old
    constraint numbered versions per role title only.
    """
    with op.batch_alter_table('resumes', schema=None) as batch_op:
        batch_op.drop_constraint('uq_resumes_version', type_='unique')
        batch_op.drop_column('company')
        batch_op.create_unique_constraint(_old_constraint_name(), OLD_COLUMNS)

    with op.batch_alter_table('drafts', schema=None) as batch_op:
        batch_op.drop_column('company')
