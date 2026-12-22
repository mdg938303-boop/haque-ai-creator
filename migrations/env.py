from alembic import context
from app.core import engine, Base
import app.main  # registers every model

with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
