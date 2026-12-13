from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import health
from app.database import engine
from app.models import Base


@asynccontextmanager
async def lifespan(app: FastAPI):
    # runs once when the server starts: creates missing tables only
    Base.metadata.create_all(engine)
    yield


app = FastAPI(lifespan=lifespan)

app.include_router(health.router)