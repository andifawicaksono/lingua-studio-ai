from __future__ import annotations

import re
from pathlib import Path

from loguru import logger
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import StaticPool

from app.config import get_settings

_engine: AsyncEngine | None = None
_session_factory: async_sessionmaker[AsyncSession] | None = None


def _build_db_url(db_path: Path) -> str:
    return f"sqlite+aiosqlite:///{db_path}"


def get_engine() -> AsyncEngine:
    if _engine is None:
        raise RuntimeError("Database engine not initialised. Call init_db() first.")
    return _engine


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    if _session_factory is None:
        raise RuntimeError("Session factory not initialised. Call init_db() first.")
    return _session_factory


async def get_session() -> AsyncSession:
    """FastAPI dependency that yields an AsyncSession."""
    factory = get_session_factory()
    async with factory() as session:
        yield session


async def init_db() -> None:
    """Create the engine, configure SQLite pragmas, and run migrations."""
    global _engine, _session_factory

    settings = get_settings()
    db_url = _build_db_url(settings.DB_PATH)  # type: ignore[arg-type]

    _engine = create_async_engine(
        db_url,
        echo=False,
        connect_args={
            "check_same_thread": False,
        },
        poolclass=StaticPool,
    )

    await _apply_pragmas(_engine)

    _session_factory = async_sessionmaker(
        _engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
        autocommit=False,
    )

    await _run_migrations(_engine)
    logger.info("Database initialised at {}", settings.DB_PATH)


async def close_db() -> None:
    global _engine
    if _engine is not None:
        await _engine.dispose()
        _engine = None
        logger.info("Database connection closed")


async def _apply_pragmas(engine: AsyncEngine) -> None:
    """Set SQLite performance and correctness pragmas."""
    pragmas = [
        "PRAGMA journal_mode=WAL",       # better concurrent reads
        "PRAGMA synchronous=NORMAL",      # safe with WAL
        "PRAGMA foreign_keys=ON",
        "PRAGMA cache_size=-32000",       # 32 MB page cache
        "PRAGMA temp_store=MEMORY",
    ]
    async with engine.begin() as conn:
        for pragma in pragmas:
            await conn.exec_driver_sql(pragma)


# Captures BEGIN/END keywords, semicolons, string literals, and comments.
# Used by _split_sql_statements to avoid splitting inside trigger bodies.
_SQL_TOKEN_RE = re.compile(
    r"(\bBEGIN\b|\bEND\b|;|'(?:''|[^'])*'|\"(?:\"\"|[^\"])*\"|--[^\n]*|/\*.*?\*/)",
    re.IGNORECASE | re.DOTALL,
)


def _split_sql_statements(sql: str) -> list[str]:
    """Split SQL text into individual statements, respecting BEGIN…END blocks.

    A naive split(';') cuts CREATE TRIGGER bodies before their END; which
    causes sqlite3.OperationalError: incomplete input. This tokeniser tracks
    BEGIN/END nesting depth and only splits on top-level semicolons.
    """
    tokens = _SQL_TOKEN_RE.split(sql)
    statements: list[str] = []
    buf: list[str] = []
    depth = 0

    for tok in tokens:
        upper = tok.strip().upper()
        if upper == "BEGIN":
            depth += 1
            buf.append(tok)
        elif upper == "END":
            depth = max(depth - 1, 0)
            buf.append(tok)
        elif tok == ";" and depth == 0:
            stmt = "".join(buf).strip()
            if stmt:
                statements.append(stmt)
            buf = []
        else:
            buf.append(tok)

    remainder = "".join(buf).strip()
    if remainder:
        statements.append(remainder)

    return statements


async def _run_migrations(engine: AsyncEngine) -> None:
    """Execute all .sql migration files in order."""
    migrations_dir = Path(__file__).parent / "migrations"
    if not migrations_dir.exists():
        logger.debug("No migrations directory found, skipping")
        return

    sql_files = sorted(migrations_dir.glob("*.sql"))
    if not sql_files:
        logger.debug("No migration files found")
        return

    async with engine.begin() as conn:
        for sql_file in sql_files:
            logger.info("Applying migration: {}", sql_file.name)
            sql = sql_file.read_text(encoding="utf-8")
            for stmt in _split_sql_statements(sql):
                await conn.exec_driver_sql(stmt)
