"""Invented demo data (no real people).

Used by seed.py and, when DEMO_SEED=1, by the app at startup so the public
demo always has fresh dates.
"""
from datetime import date, datetime, time, timedelta

import bcrypt
from sqlmodel import Session, select

from .db import engine, init_db
from .models import Appointment, QueueTicket, User

STAFF_EMAIL = "staff.demo@example.com"
STAFF_PASSWORD = "DemoStaff-2026"
STUDENT_PASSWORD = "DemoStudent-2026"

# (first, last, gender, age, program level)
STUDENTS = [
    ("Maya", "Thompson", "Female", 20, "Undergraduate"),
    ("Liam", "Chen", "Male", 22, "Undergraduate"),
    ("Sofia", "Alvarez", "Female", 24, "Graduate (Master's)"),
    ("Noah", "Singh", "Male", 27, "PhD"),
    ("Ava", "Murphy", "Female", 19, "Undergraduate"),
    ("Ethan", "Walsh", "Male", 23, "Diploma/Certificate"),
    ("Zara", "Ahmed", "Female", 25, "Graduate (Master's)"),
    ("Lucas", "Penney", "Male", 21, "Undergraduate"),
]
NOTES = ["Routine check-up", "Vaccination visit", "Follow-up visit",
         "Prescription renewal", "General consultation"]
# (appointment status, queue state or None for no ticket)
PLAN = [
    ("completed", "done"), ("completed", "done"), ("booked", "in_room"),
    ("booked", "called"), ("booked", "waiting"), ("booked", "waiting"),
    ("booked", "waiting"), ("cancelled", None),
]


def _hash(pw: str) -> str:
    return bcrypt.hashpw(pw.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def _next_weekday(d: date) -> date:
    while d.weekday() >= 5:
        d += timedelta(days=1)
    return d


def _wipe(session: Session) -> None:
    for model in (QueueTicket, Appointment, User):
        for row in session.exec(select(model)).all():
            session.delete(row)
    session.commit()


def seed_demo_data(reset: bool = False) -> bool:
    """Create the demo data. Returns False if data already exists and reset is False."""
    init_db()
    with Session(engine) as session:
        if reset:
            _wipe(session)
        elif session.exec(select(User)).first():
            return False

        session.add(User(email=STAFF_EMAIL, password_hash=_hash(STAFF_PASSWORD),
                         role="staff", full_name="Demo Staff"))
        students = []
        for first, last, gender, age, program in STUDENTS:
            u = User(email=f"{first}.{last}@example.com".lower(),
                     password_hash=_hash(STUDENT_PASSWORD), role="student",
                     full_name=f"{first} {last}", gender=gender, age=age,
                     program_level=program,
                     student_number=f"S{1000001 + len(students)}")
            session.add(u)
            students.append(u)
        session.commit()

        day = _next_weekday(date.today())
        for i, (u, (status, state)) in enumerate(zip(students, PLAN)):
            start = datetime.combine(day, time(10, 0)) + timedelta(minutes=15 * i)
            appt = Appointment(
                user_id=u.id, user_email=u.email, student_id=f"S{1000001 + i}",
                slot_start=start, slot_end=start + timedelta(minutes=15),
                status=status, additional_notes=NOTES[i % len(NOTES)],
            )
            session.add(appt)
            session.commit()
            session.refresh(appt)
            if state:
                session.add(QueueTicket(appointment_id=appt.id, state=state))
        session.commit()
    return True
