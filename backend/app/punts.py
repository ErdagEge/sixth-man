"""Saved punt settings (set by hand in the app; no auto-detection)."""

from sqlalchemy import delete, select

from app.db import SessionLocal
from app.engine.zscores import validate_punts
from app.models import PuntSetting


def get_punted() -> list[str]:
    with SessionLocal() as session:
        saved = session.scalars(select(PuntSetting.category).where(PuntSetting.punted)).all()
    # Ignore anything stale or unknown rather than failing a page load.
    try:
        return validate_punts(saved)
    except ValueError:
        return []


def set_punted(categories: list[str]) -> list[str]:
    """Save exactly these categories as punted. Raises ValueError for bad input."""
    punted = validate_punts(categories)
    with SessionLocal() as session:
        session.execute(delete(PuntSetting))
        session.add_all(PuntSetting(category=c, punted=True) for c in punted)
        session.commit()
    return punted
