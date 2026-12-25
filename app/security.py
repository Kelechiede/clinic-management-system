from fastapi import HTTPException, Request, Depends, Header, status
from sqlmodel import Session, select
from typing import Optional
from .db import engine
from .models import User

def require_staff(request: Request):
    """
    Verify that the current session belongs to a staff member.
    Uses session-based authentication instead of headers.
    """
    # Check session for staff authentication
    is_staff = request.session.get("is_staff", False)
    user_role = request.session.get("user_role", "")
    
    if not is_staff or user_role not in ["staff", "admin"]:
        raise HTTPException(
            status_code=403, 
            detail="Access denied - staff authentication required"
        )
    
    return True

def get_current_user(request: Request):
    """
    Get current authenticated user from session.
    Returns User object or raises 401 if not authenticated.
    """
    user_email = request.session.get("user_email")
    if not user_email:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    with Session(engine) as session:
        user = session.exec(select(User).where(User.email == user_email)).first()
        if not user:
            raise HTTPException(status_code=401, detail="Invalid session")
        return user

def get_current_user_optional(request: Request):
    """
    Get current authenticated user from session.
    Returns User object or None if not authenticated (no exception).
    """
    user_email = request.session.get("user_email")
    if not user_email:
        return None
    
    with Session(engine) as session:
        user = session.exec(select(User).where(User.email == user_email)).first()
        return user

# Legacy header-based authentication (kept for backwards compatibility)
def require_staff_header(
    x_role: Optional[str] = Header(None, alias="X-Role"),
    x_staff: Optional[str] = Header(None, alias="X-Staff"),
):
    """
    Legacy header-based staff authentication.
    Accept either: X-Role: staff OR X-Staff: true
    Note: This is less secure than session-based auth.
    """
    is_staff = (x_role or "").lower() == "staff" or (x_staff or "").lower() == "true"
    if not is_staff:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Staff only")
    return True

def whoami(request: Request):
    """
    Returns the current user role and email from session.
    Replaces the old header-based whoami function.
    """
    user_email = request.session.get("user_email")
    user_role = request.session.get("user_role", "anonymous")
    is_staff = request.session.get("is_staff", False)
    
    return {
        "role": user_role,
        "email": user_email,
        "is_staff": is_staff,
        "authenticated": bool(user_email)
    }