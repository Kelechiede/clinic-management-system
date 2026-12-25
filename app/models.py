from datetime import datetime
from typing import Optional, ClassVar, Tuple, Any
from sqlmodel import SQLModel, Field
from sqlalchemy import Index


class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    email: str
    password_hash: Optional[str] = None  # Make it Optional initially
    role: str = "student"  # 'student' | 'staff'
    full_name: Optional[str] = None
    gender: Optional[str] = None
    age: Optional[int] = None
    student_number: Optional[str] = None
    program_level: Optional[str] = None  # Undergraduate | Graduate (Master's) | PhD | ...
    created_at: Optional[datetime] = Field(default_factory=datetime.utcnow)

class Appointment(SQLModel, table=True):
    __tablename__: ClassVar[str] = "appointments"
    __table_args__: ClassVar[Tuple[Any, ...]] = (
        Index("ix_appointments_slot_start", "slot_start"),
        Index("ix_appointments_user_id", "user_id"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int
    user_email: Optional[str] = None  # ADD THIS
    student_id: Optional[str] = None  # ADD THIS
    slot_start: datetime
    slot_end: datetime
    status: str = "booked"  # 'booked' | 'cancelled' | 'completed'
    additional_notes: Optional[str] = None  # ADD THIS
    created_at: datetime = Field(default_factory=datetime.utcnow)  # ADD THIS


class QueueTicket(SQLModel, table=True):
    __tablename__: ClassVar[str] = "queue_tickets"
    __table_args__: ClassVar[Tuple[Any, ...]] = (
        Index("ix_queue_state", "state"),
        Index("ix_queue_appt", "appointment_id"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    appointment_id: int
    state: str = "waiting"  # 'waiting' | 'called' | 'in_room' | 'done'
    updated_at: datetime = Field(default_factory=datetime.utcnow)
