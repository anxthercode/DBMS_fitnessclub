from migrations.sql import execute

revision = "0007_report_indexes"
down_revision = "0006_trainer_portraits"
branch_labels = depends_on = None

def upgrade():
    execute("""
        CREATE INDEX IF NOT EXISTS payments_succeeded_created_at_idx
        ON payments (created_at, order_id)
        WHERE status = 'succeeded';
    """)
    execute("""
        CREATE INDEX IF NOT EXISTS orders_client_id_desc_idx
        ON orders (client_id, id DESC);
    """)


def downgrade():
    execute("DROP INDEX IF EXISTS orders_client_id_desc_idx")
    execute("DROP INDEX IF EXISTS payments_succeeded_created_at_idx")