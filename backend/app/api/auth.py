import hashlib
import random
import string
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Response, Request, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import Hospital, User, HospitalMembership, MembershipRole, MembershipStatus, RefreshToken, AuditLog, PasswordResetToken
from app.schemas.auth import (
    RegisterHospitalRequest, JoinHospitalRequest, LoginRequest, TokenResponse, MeResponse,
    ForgotPasswordRequest, ResetPasswordRequest,
)
from app.security.auth import (
    hash_password, verify_password, create_access_token,
    generate_refresh_token, hash_refresh_token,
    generate_password_reset_token, is_expired,
)
from app.api.deps import get_current_user, get_auth_context, AuthContext
from app.core.config import settings

router = APIRouter(prefix="/api/auth", tags=["auth"])

REFRESH_COOKIE_NAME = "mediorchestrai_refresh"


def _generate_hospital_code() -> str:
    return "HOSP-" + "".join(random.choices(string.digits, k=4))


def _issue_session(response: Response, db: Session, user: User, hospital: Hospital, role: str) -> TokenResponse:
    access_token = create_access_token(user_id=str(user.id), hospital_id=str(hospital.id), role=role)
    raw_refresh, refresh_hash, expires_at = generate_refresh_token()
    db.add(RefreshToken(user_id=user.id, token_hash=refresh_hash, expires_at=expires_at))
    user.last_login_at = datetime.now(timezone.utc)
    db.commit()

    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=raw_refresh,
        httponly=True,
        secure=False,  # set True behind HTTPS in production
        samesite="lax",
        max_age=60 * 60 * 24 * 7,
        path="/api/auth",
    )
    return TokenResponse(
        access_token=access_token, role=role, hospital_id=hospital.id,
        hospital_code=hospital.public_hospital_code, user_id=user.id, full_name=user.full_name,
    )


@router.post("/register-hospital", response_model=TokenResponse)
def register_hospital(payload: RegisterHospitalRequest, response: Response, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == payload.admin_email).first():
        raise HTTPException(status_code=400, detail="An account with this email already exists")

    code = _generate_hospital_code()
    while db.query(Hospital).filter(Hospital.public_hospital_code == code).first():
        code = _generate_hospital_code()

    hospital = Hospital(
        public_hospital_code=code,
        name=payload.hospital_name,
        hospital_type=payload.hospital_type,
        registration_number=payload.registration_number,
        official_email=str(payload.official_email or payload.admin_email),
        address=payload.address,
        city=payload.city,
        timezone=payload.timezone,
        total_beds=payload.total_beds,
        icu_beds=payload.icu_beds,
        emergency_beds=payload.emergency_beds,
    )
    db.add(hospital)
    db.flush()

    user = User(
        email=payload.admin_email, password_hash=hash_password(payload.admin_password),
        full_name=payload.admin_full_name,
    )
    db.add(user)
    db.flush()

    membership = HospitalMembership(
        hospital_id=hospital.id, user_id=user.id,
        role=MembershipRole.HOSPITAL_ADMIN, membership_status=MembershipStatus.ACTIVE,
    )
    db.add(membership)
    db.add(AuditLog(hospital_id=hospital.id, user_id=user.id, action="HOSPITAL_REGISTERED",
                     entity_type="hospital", entity_id=str(hospital.id), log_metadata={"code": code}))
    db.commit()
    db.refresh(hospital)
    db.refresh(user)

    return _issue_session(response, db, user, hospital, MembershipRole.HOSPITAL_ADMIN.value)


@router.post("/join-hospital", response_model=TokenResponse)
def join_hospital(payload: JoinHospitalRequest, response: Response, db: Session = Depends(get_db)):
    hospital = db.query(Hospital).filter(Hospital.public_hospital_code == payload.hospital_code).first()
    if hospital is None:
        raise HTTPException(status_code=404, detail="No hospital found with that Organization ID")
    if db.query(User).filter(User.email == payload.email).first():
        raise HTTPException(status_code=400, detail="An account with this email already exists")

    # Requested role is honored except HOSPITAL_ADMIN, which requires a
    # separate invitation workflow (not yet implemented) rather than
    # letting any self-signup grant admin rights.
    safe_role = payload.requested_role if payload.requested_role != "HOSPITAL_ADMIN" else "VIEWER"
    try:
        role_enum = MembershipRole(safe_role)
    except ValueError:
        role_enum = MembershipRole.VIEWER

    user = User(email=payload.email, password_hash=hash_password(payload.password), full_name=payload.full_name)
    db.add(user)
    db.flush()
    membership = HospitalMembership(
        hospital_id=hospital.id, user_id=user.id, role=role_enum, membership_status=MembershipStatus.ACTIVE,
    )
    db.add(membership)
    db.add(AuditLog(hospital_id=hospital.id, user_id=user.id, action="USER_JOINED_HOSPITAL",
                     entity_type="user", entity_id=str(user.id), log_metadata={"role": role_enum.value}))
    db.commit()
    db.refresh(user)

    return _issue_session(response, db, user, hospital, role_enum.value)


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, response: Response, db: Session = Depends(get_db)):
    hospital = db.query(Hospital).filter(Hospital.public_hospital_code == payload.hospital_code).first()
    user = db.query(User).filter(User.email == payload.email).first()

    # Deliberately identical error for wrong email / wrong org / wrong
    # password so we don't leak which part was incorrect.
    invalid = HTTPException(status_code=401, detail="Invalid email, password or organization ID")

    if hospital is None or user is None:
        raise invalid
    if not verify_password(payload.password, user.password_hash):
        raise invalid

    membership = (
        db.query(HospitalMembership)
        .filter(
            HospitalMembership.user_id == user.id,
            HospitalMembership.hospital_id == hospital.id,
            HospitalMembership.membership_status == MembershipStatus.ACTIVE,
        )
        .first()
    )
    if membership is None:
        raise invalid
    if user.status != "ACTIVE" or hospital.status != "ACTIVE":
        raise HTTPException(status_code=403, detail="Account or hospital is not active")

    return _issue_session(response, db, user, hospital, membership.role.value)


@router.post("/refresh", response_model=TokenResponse)
def refresh(request: Request, response: Response, db: Session = Depends(get_db)):
    raw = request.cookies.get(REFRESH_COOKIE_NAME)
    if not raw:
        raise HTTPException(status_code=401, detail="No refresh token")
    token_hash = hash_refresh_token(raw)
    token_row = db.query(RefreshToken).filter(RefreshToken.token_hash == token_hash).first()
    if token_row is None or token_row.revoked_at is not None or is_expired(token_row.expires_at):
        raise HTTPException(status_code=401, detail="Refresh token invalid or expired")

    user = db.get(User, token_row.user_id)
    # Re-derive the hospital from the user's current active membership(s).
    # For a user with exactly one active membership this is unambiguous;
    # multi-hospital users must re-authenticate with an explicit hospital
    # code (kept simple deliberately for this phase).
    membership = (
        db.query(HospitalMembership)
        .filter(HospitalMembership.user_id == user.id, HospitalMembership.membership_status == MembershipStatus.ACTIVE)
        .first()
    )
    if membership is None:
        raise HTTPException(status_code=403, detail="No active hospital membership")
    hospital = db.get(Hospital, membership.hospital_id)

    token_row.revoked_at = datetime.now(timezone.utc)
    db.commit()

    return _issue_session(response, db, user, hospital, membership.role.value)


@router.post("/logout")
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    raw = request.cookies.get(REFRESH_COOKIE_NAME)
    if raw:
        token_hash = hash_refresh_token(raw)
        token_row = db.query(RefreshToken).filter(RefreshToken.token_hash == token_hash).first()
        if token_row and token_row.revoked_at is None:
            token_row.revoked_at = datetime.now(timezone.utc)
            db.commit()
    response.delete_cookie(REFRESH_COOKIE_NAME, path="/api/auth")
    return {"status": "logged_out"}


@router.get("/me", response_model=MeResponse)
def me(ctx: AuthContext = Depends(get_auth_context)):
    return MeResponse(
        id=ctx.user.id, email=ctx.user.email, full_name=ctx.user.full_name, role=ctx.role,
        hospital_id=ctx.hospital.id, hospital_code=ctx.hospital.public_hospital_code, hospital_name=ctx.hospital.name,
    )


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    hospital = db.query(Hospital).filter(Hospital.public_hospital_code == payload.hospital_code).first()
    user = db.query(User).filter(User.email == payload.email).first()

    generic_response = {"status": "if_account_exists_email_sent"}

    if hospital is None or user is None:
        return generic_response

    membership = (
        db.query(HospitalMembership)
        .filter(
            HospitalMembership.user_id == user.id,
            HospitalMembership.hospital_id == hospital.id,
            HospitalMembership.membership_status == MembershipStatus.ACTIVE,
        )
        .first()
    )
    if membership is None:
        return generic_response

    raw_token, token_hash, expires_at = generate_password_reset_token()
    db.add(PasswordResetToken(user_id=user.id, token_hash=token_hash, expires_at=expires_at))
    db.add(AuditLog(hospital_id=hospital.id, user_id=user.id, action="PASSWORD_RESET_REQUESTED",
                     entity_type="user", entity_id=str(user.id), log_metadata={}))
    db.commit()

    response = dict(generic_response)
    if settings.ENVIRONMENT != "production":
        response["dev_reset_token"] = raw_token
        response["dev_note"] = "Token exposed only because ENVIRONMENT != production"
    return response


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    token_hash = hashlib.sha256(payload.reset_token.encode()).hexdigest()
    token_row = db.query(PasswordResetToken).filter(PasswordResetToken.token_hash == token_hash).first()

    invalid = HTTPException(status_code=400, detail="Reset token is invalid, expired, or already used")
    if token_row is None or token_row.used_at is not None or is_expired(token_row.expires_at):
        raise invalid

    user = db.get(User, token_row.user_id)
    if user is None:
        raise invalid

    user.password_hash = hash_password(payload.new_password)
    token_row.used_at = datetime.now(timezone.utc)
    db.query(RefreshToken).filter(
        RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None),
    ).update({"revoked_at": datetime.now(timezone.utc)})
    db.add(AuditLog(hospital_id=None, user_id=user.id, action="PASSWORD_RESET_COMPLETED",
                     entity_type="user", entity_id=str(user.id), log_metadata={}))
    db.commit()
    return {"status": "password_updated"}
