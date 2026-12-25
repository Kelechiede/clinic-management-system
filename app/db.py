# app/db.py
from sqlmodel import SQLModel, create_engine
from .config import settings

connect_args = {}
if settings.database_url.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(
    settings.database_url,
    echo=False,
    connect_args=connect_args
)

def init_db():
    from .models import User, Appointment, QueueTicket
    SQLModel.metadata.create_all(engine)
