# tests/conftest.py
import os
import tempfile
from pathlib import Path

# Use a throwaway database for tests. This must happen BEFORE the app is imported.
_TEST_DB = Path(tempfile.mkdtemp()) / "test.db"
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB.as_posix()}"

import pytest
from sqlmodel import SQLModel, Session, select
from app.db import engine
from app.models import QueueTicket, Appointment, User

SQLModel.metadata.create_all(engine)


@pytest.fixture(autouse=True)
def clean_db():
    """Wipe tables before each test so tests don't affect each other."""
    with Session(engine) as session:
        for t in session.exec(select(QueueTicket)).all():
            session.delete(t)
        for a in session.exec(select(Appointment)).all():
            session.delete(a)
        for u in session.exec(select(User)).all():
            session.delete(u)
        session.commit()
    yield


from app.main import app
from app.security import require_staff


@pytest.fixture
def staff():
    """Pretend the request comes from a logged-in staff member."""
    app.dependency_overrides[require_staff] = lambda: True
    yield
    app.dependency_overrides.pop(require_staff, None)
