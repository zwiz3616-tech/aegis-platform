"""Creates all tables from the SQLAlchemy models if they don't already exist.

No Alembic migrations were generated for this project (see alembic/versions),
so this is the schema bootstrap used for a fresh deployment database. Safe to
run on every container start: create_all only creates missing tables.

Run with: python -m app.scripts.create_tables
"""

import asyncio

from app import models  # noqa: F401  ensures all models are registered on Base.metadata
from app.core.db import Base, engine


async def main() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


if __name__ == "__main__":
    asyncio.run(main())
