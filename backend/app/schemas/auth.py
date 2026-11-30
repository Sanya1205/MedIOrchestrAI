import uuid
from pydantic import BaseModel, EmailStr, Field


class RegisterHospitalRequest(BaseModel):
    admin_full_name: str
    admin_email: EmailStr
    admin_password: str = Field(min_length=8)
    hospital_name: str
    hospital_type: str = "Multi-Speciality"
    registration_number: str = ""
    official_email: EmailStr | None = None
    address: str = ""
    city: str = ""
    timezone: str = "UTC"
    total_beds: int = 0
    icu_beds: int = 0
    emergency_beds: int = 0


class JoinHospitalRequest(BaseModel):
    full_name: str
    email: EmailStr
    password: str = Field(min_length=8)
    hospital_code: str
    requested_role: str = "VIEWER"


class LoginRequest(BaseModel):
    email: EmailStr
    password: str
    hospital_code: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    hospital_id: uuid.UUID
    hospital_code: str
    user_id: uuid.UUID
    full_name: str


class MeResponse(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str
    role: str
    hospital_id: uuid.UUID
    hospital_code: str
    hospital_name: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr
    hospital_code: str


class ResetPasswordRequest(BaseModel):
    reset_token: str
    new_password: str = Field(min_length=8)
