from fastapi import APIRouter

router = APIRouter(prefix="/api")


@router.get("/health")
def health() -> dict:
    return {"status": "ok"}


@router.get("/hello")
def hello() -> dict:
    return {"message": "Hello from the Sixth Man backend"}
