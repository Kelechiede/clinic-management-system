# app/services/appointments.py
from __future__ import annotations

from datetime import datetime, date, time, timedelta
from typing import Iterable, Tuple

from sqlmodel import Session, select

from ..models import Appointment

# ---- Clinic configuration ----
SLOT_MINUTES: int = 15
CLINIC_OPEN: time = time(9, 0)   # 09:00
CLINIC_CLOSE: time = time(17, 0) # 17:00

def generate_slots(day: date) -> Iterable[Tuple[datetime, datetime]]:
    """
    Yield all (start, end) 15-min slots between CLINIC_OPEN and CLINIC_CLOSE for the given day.
    """
    day_start = datetime.combine(day, CLINIC_OPEN)
    day_end = datetime.combine(day, CLINIC_CLOSE)
    cur = day_start
    step = timedelta(minutes=SLOT_MINUTES)
    while cur + step <= day_end:
        yield cur, cur + step
        cur += step

def within_hours(start: datetime, end: datetime) -> bool:
    """
    Validate that start/end are a positive window on the SAME day and within clinic hours.
    """
    if start >= end:
        return False
    if start.date() != end.date():
        # keep it simple: do not allow crossing days
        return False

    open_dt = datetime.combine(start.date(), CLINIC_OPEN)
    close_dt = datetime.combine(start.date(), CLINIC_CLOSE)

    # start must be on/after open, end must be on/before close
    return open_dt <= start and end <= close_dt

def has_overlap(session: Session, start: datetime, end: datetime) -> bool:
    """
    Return True if any existing appointment overlaps the window (start, end).
    Overlap rule: (existing.start < end) AND (existing.end > start)
    """
    stmt = select(Appointment).where(
        Appointment.slot_start < end,
        Appointment.slot_end > start,
    )
    hit = session.exec(stmt).first()
    return hit is not None
