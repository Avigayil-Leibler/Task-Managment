from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import auth, comments, health, projects, tasks, task_history, users
from app.api.errors import register_error_handlers
from app.api.middleware import register_request_logging
from app.database import engine
from app.logging_config import setup_logging
from app.models import Base


@asynccontextmanager
async def lifespan(app: FastAPI):
    # runs once when the server starts: creates missing tables only
    Base.metadata.create_all(engine)
    yield

bug for learning branches 
setup_logging()

app = FastAPI(lifespan=lifespan)

register_error_handlers(app)
register_request_logging(app)

app.include_router(health.router)
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(projects.router)
app.include_router(tasks.router)
app.include_router(comments.router)
app.include_router(task_history.router)