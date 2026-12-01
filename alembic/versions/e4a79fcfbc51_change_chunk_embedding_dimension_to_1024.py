"""change chunk embedding dimension to 1024

Revision ID: e4a79fcfbc51
Revises: 044c97c8cfd5
Create Date: 2026-11-25 20:03:55.766001

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e4a79fcfbc51'
down_revision: Union[str, Sequence[str], None] = '044c97c8cfd5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
