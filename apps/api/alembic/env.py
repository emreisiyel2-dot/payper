import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy.ext.asyncio import create_async_engine

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Import all models so they register with Base
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from core.db import Base
import domains.venue.models  # noqa
import domains.session.models  # noqa
import domains.menu.models  # noqa
import domains.order.models  # noqa
import domains.split.models  # noqa
import domains.payment.models  # noqa
import domains.pos.models  # noqa
import domains.merchant.models  # noqa
import core.audit  # noqa

target_metadata = Base.metadata


def get_url():
    from core.config import settings
    return settings.DATABASE_URL


def run_migrations_offline() -> None:
    url = get_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection):
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    engine = create_async_engine(get_url())
    async with engine.connect() as conn:
        await conn.run_sync(do_run_migrations)
    await engine.dispose()


def run_migrations_online() -> None:
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
