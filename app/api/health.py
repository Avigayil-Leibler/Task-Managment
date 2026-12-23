from fastapi import APIRouter

router = APIRouter()


# async: no blocking work here, so it can run directly on the event loop.
# Endpoints that use the database stay "def", because the driver is synchronous.
@router.get("/health")
async def health_check():
    return {"status": "ok"}