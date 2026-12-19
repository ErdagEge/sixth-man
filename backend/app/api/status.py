from fastapi import APIRouter, HTTPException

from app.data import get_snapshot
from app.ingest.jobs import is_ingest_running, latest_runs, start_background_ingest
from app.models import IngestRun

router = APIRouter(prefix="/api")


def _run_dict(run: IngestRun | None) -> dict | None:
    if run is None:
        return None
    return {
        "id": run.id,
        "status": run.status,
        "season": run.season,
        # Stored in UTC; the "Z" lets the browser show local time.
        "started_at": run.started_at.isoformat() + "Z",
        "finished_at": run.finished_at.isoformat() + "Z" if run.finished_at else None,
        "players_count": run.players_count,
        "game_logs_count": run.game_logs_count,
        "data_through": run.data_through.isoformat() if run.data_through else None,
        "message": run.message,
    }


@router.get("/status")
def status() -> dict:
    """What data the app has, and how the last refresh went."""
    snap = get_snapshot()
    last, last_ok = latest_runs()
    return {
        "season": snap.season,
        "has_data": snap.has_data,
        "data_through": snap.as_of.isoformat() if snap.as_of else None,
        "data_version": snap.version,
        "refreshing": is_ingest_running() or (last is not None and last.status == "running"),
        "last_run": _run_dict(last),
        "last_success": _run_dict(last_ok),
    }


@router.post("/refresh", status_code=202)
def refresh() -> dict:
    """Start pulling fresh NBA data in the background. Poll /api/status for progress."""
    if not start_background_ingest():
        raise HTTPException(status_code=409, detail="A refresh is already running.")
    return {"started": True}
