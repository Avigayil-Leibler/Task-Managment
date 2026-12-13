from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import settings

# Manages the pool of connections to the database (does not connect yet)
engine = create_engine(settings.database_url, pool_pre_ping=True)

# Factory that creates one Session ("conversation" with the database) at a time
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db():
    # One Session per request, always closed at the end
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
