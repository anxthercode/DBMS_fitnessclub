"""Optimize each trainer's ordered schedule."""

from migrations.sql import execute

revision = "0008_trainer_schedule_index"
down_revision = "0007_report_indexes"
branch_labels = depends_on = None


def upgrade():
    execute("""
        CREATE INDEX training_slots_trainer_starts_id_idx
        ON training_slots (trainer_id, starts_at, id);
    """)


def downgrade():
    execute("DROP INDEX training_slots_trainer_starts_id_idx")
