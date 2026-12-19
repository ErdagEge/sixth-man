from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.engine.zscores import CATEGORIES, CATEGORY_LABELS
from app.punts import get_punted, set_punted

router = APIRouter(prefix="/api")


class PuntUpdate(BaseModel):
    punted: list[str]


def _response(punted: list[str]) -> dict:
    return {
        "categories": [{"key": c, "label": CATEGORY_LABELS[c]} for c in CATEGORIES],
        "punted": punted,
    }


@router.get("/punts")
def read_punts() -> dict:
    return _response(get_punted())


@router.put("/punts")
def save_punts(update: PuntUpdate) -> dict:
    try:
        return _response(set_punted(update.punted))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
