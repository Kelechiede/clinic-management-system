from datetime import datetime
from typing import Optional  # ADD THIS LINE
from pydantic import BaseModel, EmailStr, field_validator, model_validator
class UserCreate(BaseModel):
    email: EmailStr
    role: str = "student"
    password: Optional[str] = None  # Add this field

class AppointmentCreate(BaseModel):
    user_id: int
    user_email: str | None = None  # ADD THIS
    student_id: str | None = None  # ADD THIS
    slot_start: datetime
    slot_end: datetime
    additional_notes: str | None = None  # ADD THIS
    additional_info: dict | None = None  # ADD THIS (for the metadata your student form sends)

    @model_validator(mode="after")
    def check_window(self):
        if self.slot_end <= self.slot_start:
            raise ValueError("slot_end must be after slot_start")
        return self

