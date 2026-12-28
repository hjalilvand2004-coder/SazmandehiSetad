"""Database setup: SQLite by default, switchable via DATABASE_URL env (e.g. PostgreSQL)."""
import os

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # backend/
DATA_DIR = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)

DATABASE_URL = os.environ.get(
    "DATABASE_URL", f"sqlite:///{os.path.join(DATA_DIR, 'recruitment.db')}"
)

engine_kwargs = {}
if DATABASE_URL.startswith("sqlite"):
    engine_kwargs["connect_args"] = {"check_same_thread": False}

engine = create_engine(DATABASE_URL, **engine_kwargs)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


def ensure_lightweight_migrations(engine) -> None:
    """ALTER-based column additions for existing databases (SQLite/PostgreSQL safe best-effort)."""
    from sqlalchemy import text

    statements = [
        ("recruitment_requests", "org_unit_id", "INTEGER"),
        ("recruitment_requests", "org_unit_name", "VARCHAR(128)"),
    ]
    with engine.connect() as conn:
        for table, column, ddl in statements:
            try:
                conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}"))
                conn.commit()
            except Exception:
                pass  # column already exists (or table not created yet)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
