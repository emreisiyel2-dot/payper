from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from core.config import settings

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.ENVIRONMENT == "development",
    pool_pre_ping=True,
)

async_session_maker = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def get_db():
    async with async_session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def create_all_tables():
    # Import all models so they register with Base
    import domains.venue.models  # noqa
    import domains.session.models  # noqa
    import domains.menu.models  # noqa
    import domains.order.models  # noqa
    import domains.split.models  # noqa
    import domains.payment.models  # noqa
    import domains.pos.models  # noqa
    import domains.merchant.models  # noqa
    import core.audit  # noqa

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
