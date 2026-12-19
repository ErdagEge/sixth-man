import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import players, punts, routes, status
from app.db import init_db
from app.ingest.jobs import mark_interrupted_runs

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    mark_interrupted_runs()
    yield


app = FastAPI(title="Sixth Man", version="0.1.0", lifespan=lifespan)
app.include_router(routes.router)
app.include_router(status.router)
app.include_router(players.router)
app.include_router(punts.router)
