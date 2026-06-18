from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from .models import Base

DATA_DIR = Path.home() / ".sshmen"
DB_PATH = DATA_DIR / "sshmen.db"
_engine = None


def get_engine():
    global _engine
    if _engine is None:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        _engine = create_engine(f"sqlite:///{DB_PATH}", echo=False)
    return _engine


def init_db():
    engine = get_engine()
    Base.metadata.create_all(engine)
    _migrate(engine)


def _migrate(engine):
    with engine.connect() as conn:
        from sqlalchemy import text
        try:
            conn.execute(text("ALTER TABLE hosts ADD COLUMN ip TEXT"))
            conn.commit()
        except Exception:
            pass


def get_session():
    return Session(get_engine())
