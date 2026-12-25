from fastapi import (
    APIRouter,
    HTTPException,
    Depends,
    Request,
    Header,
    status,
    Query,
)
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.templating import Jinja2Templates

from sqlmodel import Session, select
from typing import cast
from pydantic import BaseModel, EmailStr

from datetime import datetime, timedelta, date
import bcrypt
import io
import csv

from ..db import engine
from ..models import User, Appointment, QueueTicket
from ..schemas import UserCreate, AppointmentCreate
from ..services.notifications import send_email
from ..services.queue import advance_queue
from ..security import require_staff

# Bring in the clinic hours + slot generator + validations
from ..services.appointments import (
    CLINIC_OPEN,
    CLINIC_CLOSE,
    generate_slots,
    within_hours,
    has_overlap,
)

class AuthIn(BaseModel):
    """Authentication input model for login/signup."""
    email: EmailStr
    password: str

from pydantic import field_validator

GENDERS = ("Female", "Male", "Non-binary", "Prefer not to say")
PROGRAM_LEVELS = ("Undergraduate", "Graduate (Master's)", "PhD", "Diploma/Certificate", "Other")


class SignupIn(AuthIn):
    """Signup input: login fields plus an optional student profile."""
    full_name: str | None = None
    gender: str | None = None
    age: int | None = None
    program_level: str | None = None
    student_number: str | None = None

    @field_validator("full_name", "student_number")
    @classmethod
    def _clean_text(cls, v):
        v = (v or "").strip()
        if len(v) > 80:
            raise ValueError("must be 80 characters or fewer")
        return v or None

    @field_validator("gender")
    @classmethod
    def _check_gender(cls, v):
        if v in (None, ""):
            return None
        if v not in GENDERS:
            raise ValueError("invalid gender option")
        return v

    @field_validator("program_level")
    @classmethod
    def _check_program(cls, v):
        if v in (None, ""):
            return None
        if v not in PROGRAM_LEVELS:
            raise ValueError("invalid program level")
        return v

    @field_validator("age")
    @classmethod
    def _check_age(cls, v):
        if v is not None and not 16 <= v <= 100:
            raise ValueError("age must be between 16 and 100")
        return v


def hash_password(password: str) -> str:
    """Hash password using bcrypt."""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    """Verify password against hash."""
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

router = APIRouter()

@router.get("/health")
def health():
    """Health check endpoint to verify API is running."""
    return {"status": "ok"}

###############################
# Authentication Endpoints
###############################

@router.post("/auth/signup", response_model=dict)
def auth_signup(payload: SignupIn):
    """
    Register a new user account with proper password hashing.
    """
    with Session(engine) as session:
        # Check if user already exists
        existing = session.exec(select(User).where(User.email == payload.email.lower())).first()
        if existing:
            raise HTTPException(status_code=409, detail="Email already registered")
        
        # Create new user with hashed password
        hashed_password = hash_password(payload.password)
        user = User(
            email=payload.email.lower(), 
            password_hash=hashed_password,
            role="student",
            full_name=payload.full_name,
            gender=payload.gender,
            age=payload.age,
            program_level=payload.program_level,
            student_number=payload.student_number,
        )
        session.add(user)
        session.commit()
        
        return {"ok": True, "message": "Account created successfully"}

@router.post("/auth/login", response_model=dict)
def auth_login(payload: AuthIn, request: Request):
    """
    Authenticate user with database-stored password hash.
    """
    with Session(engine) as session:
        # Find user by email
        user = session.exec(select(User).where(User.email == payload.email.lower())).first()
        if not user or not user.password_hash:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        
        # Verify password
        if not verify_password(payload.password, user.password_hash):
            raise HTTPException(status_code=401, detail="Invalid credentials")
        
        # Create session
        request.session["user_email"] = user.email
        request.session["user_id"] = user.id
        request.session["user_role"] = user.role
        
        return {
            "authenticated": True, 
            "email": user.email, 
            "role": user.role
        }

@router.get("/auth/me", response_model=dict)
def auth_me(request: Request):
    """
    Get current authentication status and user info from session.
    """
    email = request.session.get("user_email")
    role = request.session.get("user_role", "student")
    return {
        "authenticated": bool(email), 
        "email": email,
        "role": role
    }

@router.post("/auth/logout", response_model=dict)
def auth_logout(request: Request):
    """
    Clear user session and log out.
    """
    request.session.clear()
    return {"ok": True}

# Staff-specific authentication endpoints
@router.post("/auth/staff/signup", response_model=dict)
def staff_signup(payload: AuthIn, _ok: bool = Depends(require_staff)):
    """
    Register a new staff account. Admin/existing staff only.
    """
    with Session(engine) as session:
        # Check if staff already exists
        existing = session.exec(select(User).where(User.email == payload.email.lower())).first()
        if existing:
            raise HTTPException(status_code=409, detail="Staff email already registered")
        
        # Create new staff user with hashed password
        hashed_password = hash_password(payload.password)
        user = User(
            email=payload.email.lower(), 
            password_hash=hashed_password,
            role="staff"  # Set role as staff
        )
        session.add(user)
        session.commit()
        
        return {"ok": True, "message": "Staff account created successfully"}

@router.post("/auth/staff/login", response_model=dict)
def staff_login(payload: AuthIn, request: Request):
    """
    Authenticate staff user with role verification.
    """
    with Session(engine) as session:
        # Find user by email
        user = session.exec(select(User).where(User.email == payload.email.lower())).first()
        if not user or not user.password_hash:
            raise HTTPException(status_code=401, detail="Invalid staff credentials")
        
        # Verify password
        if not verify_password(payload.password, user.password_hash):
            raise HTTPException(status_code=401, detail="Invalid staff credentials")
        
        # Verify staff role
        if user.role not in ["staff", "admin"]:
            raise HTTPException(status_code=403, detail="Access denied - staff role required")
        
        # Create session with staff flag
        request.session["user_email"] = user.email
        request.session["user_id"] = user.id
        request.session["user_role"] = user.role
        request.session["is_staff"] = True  # Add staff session flag
        
        return {
            "authenticated": True, 
            "email": user.email, 
            "role": user.role
        }

@router.post("/auth/staff/logout", response_model=dict)
def staff_logout(request: Request):
    """
    Clear staff session and log out.
    """
    request.session.clear()
    return {"ok": True, "message": "Staff logged out successfully"}

###############################
# Student Appointment Endpoints
###############################

@router.get("/my/profile", response_model=dict)
def my_profile(request: Request):
    """Profile of the logged-in student (name, gender, age, student number, program)."""
    email = request.session.get("user_email")
    if not email:
        raise HTTPException(status_code=401, detail="Login required")

    with Session(engine) as session:
        user = session.exec(select(User).where(User.email == email)).first()
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        student_number = user.student_number
        if not student_number:
            last = session.exec(
                select(Appointment)
                .where(Appointment.user_id == user.id, Appointment.student_id != None)  # noqa: E711
                .order_by(Appointment.slot_start.desc())
            ).first()
            student_number = last.student_id if last else None
        return {
            "email": user.email,
            "full_name": user.full_name,
            "gender": user.gender,
            "age": user.age,
            "student_number": student_number,
            "program_level": user.program_level,
        }


@router.get("/my/appointments", response_model=list[dict])
def my_appointments(request: Request):
    """
    Return recent and upcoming appointments for the currently authenticated student
    (based on session['user_email']). Returns 401 if not logged in.
    Shows appointments from the last 7 days and all future appointments.
    """
    email = request.session.get("user_email")
    if not email:
        raise HTTPException(status_code=401, detail="Login required")

    with Session(engine) as session:
        # Find user by session email
        user = session.exec(select(User).where(User.email == email)).first()
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        # Get recent and upcoming appointments for this user
        now = datetime.utcnow()
        week_ago = now - timedelta(days=7)  # Show appointments from last 7 days
        
        appts = session.exec(
            select(Appointment)
            .where(
                Appointment.user_id == user.id,
                Appointment.slot_start >= week_ago,
            )
            .order_by("slot_start")  # FIXED: Use string column name
        ).all()

        # Build response with queue ticket information
        items: list[dict] = []
        for a in appts:
            # Find associated queue ticket (1:1 relationship)
            ticket = session.exec(
                select(QueueTicket).where(QueueTicket.appointment_id == a.id)
            ).first()
            items.append({
                "appointment_id": int(a.id) if a.id is not None else None,
                "slot_start": a.slot_start.isoformat(),
                "slot_end": a.slot_end.isoformat(),
                "status": a.status,
                "queue_state": (ticket.state if ticket else None),
            })
        return items

###############################
# User Management Endpoints
###############################

@router.post("/users", response_model=dict)
def create_user(payload: UserCreate):
    """
    Create a new user record in the database.
    Used for administrative user creation.
    """
    with Session(engine) as session:
        # Hash password if provided
        password_hash = None
        if payload.password:  # Remove hasattr check
            password_hash = hash_password(payload.password)
        
        user = User(
            email=payload.email, 
            role=payload.role,
            password_hash=password_hash  # This is now Optional[str] which matches
        )
        session.add(user)
        session.commit()
        session.refresh(user)
        return {"id": user.id, "email": user.email, "role": user.role}

@router.post("/ping", response_model=dict)
def ping():
    """Simple ping endpoint for testing connectivity."""
    return {"ok": True}

###############################
# Appointment Management Endpoints
###############################

@router.post("/appointments", response_model=dict)
def create_appointment(payload: AppointmentCreate, request: Request):
    """
    Create a new appointment for either:
      - the logged-in session user (preferred), or
      - the user_id in the payload (fallback for legacy flows).

    Enforces clinic hours and prevents overlapping appointments.
    """
    from typing import cast

    with Session(engine) as session:
        # 1) Resolve the user id: session first, then payload.user_id
        uid: int | None = None
        session_email = request.session.get("user_email")
        
        if session_email:
            # Look up the user by email from the session (authenticated flow)
            u = session.exec(select(User).where(User.email == session_email)).first()
            if not u or u.id is None:
                raise HTTPException(status_code=401, detail="Invalid session")
            uid = int(cast(int, u.id))
        else:
            # Fallback to payload user_id (legacy path for tests, VS Code api.http)
            uid = payload.user_id

        if uid is None:
            raise HTTPException(status_code=404, detail="User not found")

        # Get user record for email notification
        user = session.get(User, uid)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        # 2) Validate appointment time is within clinic hours
        if not within_hours(payload.slot_start, payload.slot_end):
            raise HTTPException(
                status_code=422,
                detail="Appointment time outside clinic hours (09:00–17:00) or invalid window.",
            )

        # 3) Check for overlapping appointments
        if has_overlap(session, payload.slot_start, payload.slot_end):
            raise HTTPException(
                status_code=409,
                detail="Requested time overlaps an existing appointment.",
            )
        
        # 4) Create appointment record with all available data
        appt = Appointment(
            user_id=uid,
            user_email=payload.user_email or user.email,  # Use provided email or session user's email
            student_id=payload.student_id,  # Optional student ID from form
            slot_start=payload.slot_start,
            slot_end=payload.slot_end,
            status="booked",
            additional_notes=payload.additional_notes,  # Optional notes from form
        )
        session.add(appt)
        session.commit()
        session.refresh(appt)

        if appt.id is None:
            raise HTTPException(status_code=500, detail="Failed to persist appointment")

        # 5) Create associated queue ticket
        ticket = QueueTicket(appointment_id=int(appt.id), state="waiting")
        session.add(ticket)
        session.commit()
        session.refresh(ticket)

        # 6) Send confirmation notification (simulated)
        send_email(
            user.email,
            "Appointment Confirmed",
            f"Your appointment is booked for {payload.slot_start}.",
        )

        return {"appointment_id": appt.id, "queue_ticket_id": ticket.id}

@router.get("/appointments", response_model=list[dict])
def get_all_appointments(_ok: bool = Depends(require_staff)):
    """
    Get all appointments with full details for staff dashboard.
    Requires staff authentication.
    """
    with Session(engine) as session:
        # Get all appointments from database
        appts = session.exec(select(Appointment)).all()
        items = []
        
        for a in appts:
            # Get user information for fallback email
            user = session.get(User, a.user_id)
            
            # Get associated queue ticket
            ticket = session.exec(
                select(QueueTicket).where(QueueTicket.appointment_id == a.id)
            ).first()
            
            # Build comprehensive appointment record
            items.append({
                "appointment_id": a.id,
                "user_id": a.user_id,
                "user_email": a.user_email or (user.email if user else None),
                "student_id": a.student_id,
                "slot_start": a.slot_start.isoformat(),
                "slot_end": a.slot_end.isoformat(),
                "status": a.status,
                "additional_notes": a.additional_notes,
                "created_at": a.created_at.isoformat() if (hasattr(a, 'created_at') and a.created_at is not None) else None,
                "queue_ticket_id": ticket.id if ticket else None,
                "queue_state": ticket.state if ticket else None,
            })
        return items

@router.patch("/appointments/{appointment_id}/status", dependencies=[Depends(require_staff)])
def update_appointment_status(appointment_id: int, status: str = Query(..., regex="^(booked|confirmed|cancelled|completed)$")):
    """
    Update appointment status. Staff only.
    Valid statuses: booked, confirmed, cancelled, completed
    """
    with Session(engine) as session:
        appt = session.get(Appointment, appointment_id)
        if not appt:
            raise HTTPException(status_code=404, detail="Appointment not found")
        
        appt.status = status
        session.add(appt)
        session.commit()
        session.refresh(appt)
        
        return {"appointment_id": appointment_id, "status": status}

@router.delete("/appointments/{appointment_id}", status_code=204)
def cancel_appointment(appointment_id: int):
    """
    Cancel an appointment and remove associated queue ticket.
    Returns 204 No Content on success.
    """
    with Session(engine) as session:
        # Find the appointment
        appt = session.get(Appointment, appointment_id)
        if not appt:
            raise HTTPException(status_code=404, detail="Appointment not found")
        
        # Delete dependent queue ticket first (foreign key constraint)
        ticket = session.exec(select(QueueTicket).where(QueueTicket.appointment_id == appointment_id)).first()
        if ticket:
            session.delete(ticket)
        
        # Delete the appointment
        session.delete(appt)
        session.commit()
        return

###############################
# Data Export Endpoints
###############################

@router.get("/export/appointments.csv")
def export_appointments_csv(_ok: bool = Depends(require_staff)):
    """
    Export all appointments with user email and queue state as CSV.
    Requires staff authentication.
    """
    buf = io.StringIO()
    writer = csv.writer(buf)
    
    # CSV header with all relevant fields
    writer.writerow([
        "appointment_id", "user_email", "student_id", "slot_start", 
        "slot_end", "status", "queue_state", "additional_notes"
    ])

    with Session(engine) as session:
        appts = session.exec(select(Appointment)).all()
        for a in appts:
            # Get user record for fallback email
            user = session.get(User, a.user_id)
            
            # Get associated queue ticket (1:1 relationship)
            ticket = session.exec(select(QueueTicket).where(QueueTicket.appointment_id == a.id)).first()
            
            # Write appointment data to CSV
            writer.writerow([
                a.id,
                a.user_email or (user.email if user else ""),  # Use stored email first, fallback to User table
                a.student_id or "",
                a.slot_start.isoformat(),
                a.slot_end.isoformat(),
                a.status,
                (ticket.state if ticket else ""),
                a.additional_notes or ""
            ])

    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="appointments.csv"'}
    )

###############################
# Queue Management Endpoints
###############################

@router.get("/queue", response_model=list)
def get_queue():
    """
    Get all queue tickets with basic information.
    Used by staff dashboard for queue management.
    """
    with Session(engine) as session:
        tickets = session.exec(select(QueueTicket)).all()
        result = []
        
        for t in tickets:
            # Get appointment and user information for display
            appt = session.get(Appointment, t.appointment_id)
            user_email = None
            
            if appt:
                # Try to get email from appointment record first
                user_email = appt.user_email
                
                # Fallback to user table if no email stored in appointment
                if not user_email:
                    user = session.get(User, appt.user_id)
                    user_email = user.email if user else None
            
            result.append({
                "id": t.id, 
                "appointment_id": t.appointment_id, 
                "state": t.state,
                "user_email": user_email  # Include email for staff dashboard
            })
        
        return result

@router.post("/queue/advance", response_model=dict, dependencies=[Depends(require_staff)])
def advance_first_waiting():
    """
    Advance the first waiting ticket through the queue states.
    States: waiting -> called -> in_room -> done
    Requires staff authentication.
    """
    with Session(engine) as session:
        moved = advance_queue(session)
        if not moved:
            # Nothing to advance
            return {"moved": False, "message": "No waiting tickets"}
        
        # Return updated queue information
        tickets = session.exec(select(QueueTicket)).all()
        return {
            "moved": True,
            "ticket": {"id": moved.id, "state": moved.state},
            "queue": [{"id": t.id, "appointment_id": t.appointment_id, "state": t.state} for t in tickets],
        }

###############################
# Demo and Testing Endpoints
###############################

@router.post("/demo/ticket", response_model=dict)
def create_demo_ticket():
    """
    Create a demo appointment and queue ticket for testing purposes.
    Generates a fake user and appointment.
    """
    with Session(engine) as session:
        # Create a demo user with timestamp to ensure uniqueness
        demo_email = f"demo+{int(datetime.utcnow().timestamp())}@example.com"
        user = User(
            email=demo_email, 
            role="student",
            password_hash=hash_password("demo123")  # Give demo users a password
        )
        session.add(user)
        session.commit()
        session.refresh(user)
        if user.id is None:
            raise HTTPException(status_code=500, detail="User ID not persisted")
        user_id_int = cast(int, user.id)

        # Create a demo appointment starting now
        start = datetime.utcnow().replace(microsecond=0)
        end = start + timedelta(minutes=15)
        appt = Appointment(
            user_id=user_id_int, 
            user_email=user.email,  # Include email in appointment record
            slot_start=start, 
            slot_end=end
        )
        session.add(appt)
        session.commit()
        session.refresh(appt)
        if appt.id is None:
            raise HTTPException(status_code=500, detail="Appointment ID not persisted")
        appt_id_int = cast(int, appt.id)

        # Create associated queue ticket
        ticket = QueueTicket(appointment_id=appt_id_int, state="waiting")
        session.add(ticket)
        session.commit()
        session.refresh(ticket)

        return {"queue_ticket_id": ticket.id, "email": user.email}

###############################
# Metrics and Analytics Endpoints
###############################

@router.get("/metrics", response_model=dict)
def metrics():
    """
    Get queue statistics by state.
    Returns counts of tickets in each queue state.
    """
    with Session(engine) as session:
        tickets = session.exec(select(QueueTicket)).all()
        summary = {"waiting": 0, "called": 0, "in_room": 0, "done": 0}
        
        # Count tickets by state
        for t in tickets:
            if t.state in summary:
                summary[t.state] += 1
                
        return {"tickets": summary, "count": len(tickets)}

###############################
# Slot Management Endpoints
###############################

@router.get("/slots", response_model=list[dict])
def list_slots(day: str = Query(..., description="YYYY-MM-DD")):
    """
    Get available appointment slots for a specific day.
    Returns only slots that don't overlap with existing appointments.
    """
    d = date.fromisoformat(day)
    day_start = datetime.combine(d, CLINIC_OPEN)
    day_end = datetime.combine(d, CLINIC_CLOSE)

    with Session(engine) as session:
        # Get all existing appointments for the day
        appts = session.exec(
            select(Appointment).where(
                Appointment.slot_start >= day_start,
                Appointment.slot_start <= day_end,
            )
        ).all()

        # Extract booked time ranges
        bookings = [(a.slot_start, a.slot_end) for a in appts]

        def is_slot_free(start_time, end_time):
            """Check if a slot overlaps with any existing bookings."""
            return all(not (start_time < booking_end and end_time > booking_start) 
                      for booking_start, booking_end in bookings)

        # Generate available slots
        slots = []
        for slot_start, slot_end in generate_slots(d):
            if is_slot_free(slot_start, slot_end):
                slots.append({
                    "start": slot_start.isoformat(), 
                    "end": slot_end.isoformat()
                })
        
        return slots

###############################
# Template Configuration
###############################

templates = Jinja2Templates(directory="templates")

# Example template endpoint (commented out)
# @router.get("/student", response_class=HTMLResponse)
# def student_page(request: Request):
#     return templates.TemplateResponse("student.html", {"request": request})