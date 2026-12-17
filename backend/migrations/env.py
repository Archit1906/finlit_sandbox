from alembic import context

from app.core.database import Base, make_engine
from app.core.settings import Settings

settings = Settings()
if context.is_offline_mode():
    context.configure(url=settings.database_url.get_secret_value(),
                      target_metadata=Base.metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = make_engine(settings)
    try:
        with engine.connect() as connection:
            context.configure(connection=connection, target_metadata=Base.metadata)
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()
