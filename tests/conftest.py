"""Settings for the whole test run.

The values are set before any app module is imported, and they override .env,
so the tests never touch the real database.
"""
import os

os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["SECRET_KEY"] = "test-secret-key-that-is-long-enough-123456"
