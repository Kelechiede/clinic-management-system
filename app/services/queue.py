# app/services/queue.py
from typing import Optional
from sqlmodel import Session, select, col
from ..models import QueueTicket

# Allowed next-state transitions
_NEXT_STATE = {
    "waiting": "called",
    "called": "in_room",
    "in_room": "done",
}

def advance_queue(session: Session) -> Optional[QueueTicket]:
    """
    Advance the earliest non-final ticket by one step:
    waiting -> called -> in_room -> done

    Returns the updated QueueTicket, or None if nothing can be advanced.
    """
    # Use col(...) so the type checker treats fields as SQL expressions
    stmt = (
        select(QueueTicket)
        .where(col(QueueTicket.state).in_(("waiting", "called", "in_room")))
        .order_by(col(QueueTicket.id).asc())
    )
    ticket = session.exec(stmt).first()
    if not ticket:
        return None

    next_state = _NEXT_STATE.get(ticket.state)
    if not next_state:
        return None  # already final or unknown state

    ticket.state = next_state
    session.add(ticket)
    session.commit()
    session.refresh(ticket)
    return ticket
