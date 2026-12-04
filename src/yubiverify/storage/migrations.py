"""Idempotent schema creation and SQLite runtime setup."""

from sqlalchemy.ext.asyncio import AsyncEngine

from yubiverify.storage.models import Base


async def migrate(engine: AsyncEngine) -> None:
    """Create current schema and enable WAL for SQLite databases."""
    if engine.url.get_backend_name() == "sqlite":
        async with engine.connect() as connection:
            await connection.exec_driver_sql("PRAGMA foreign_keys=ON")
            await connection.exec_driver_sql("PRAGMA journal_mode=WAL")
            await connection.commit()
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
