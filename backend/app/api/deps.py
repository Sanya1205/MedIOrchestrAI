import uuid

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import User, HospitalMembership, MembershipStatus, Hospital
from app.security.auth import decode_access_token

bearer_scheme = HTTPBearer(auto_error=False)


class AuthContext:
    """Everything downstream code needs, derived ONLY from the verified JWT +
    a DB-verified membership row. The hospital_id here is authoritative -
    nothing from the request body/query/path can override it.
    """

    def __init__(self, user: User, hospital: Hospital, role: str):
        self.user = user
        self.hospital = hospital
        self.hospital_id = hospital.id
        self.role = role


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    try:
        payload = decode_access_token(credentials.credentials)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")

    user = db.get(User, uuid.UUID(payload["sub"]))
    if user is None or user.status != "ACTIVE":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found or disabled")
    return user


def get_auth_context(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AuthContext:
    """Resolves the authoritative active hospital + role for THIS session.

    The JWT's `hospital_id` claim only ever gets set by our own login/refresh
    endpoints after they've already verified a real, active membership row -
    a client cannot set or influence it. But we still never trust it blindly:
    on every single request we re-check, live against the database, that an
    ACTIVE membership for (user_id, hospital_id) still exists and that the
    hospital is still ACTIVE, and we load the role fresh from that row (not
    from the token). This means a revoked membership or suspended hospital
    takes effect immediately, and a token cannot be used to reach any
    hospital other than the one it was issued for.
    """
    payload = decode_access_token(credentials.credentials)
    token_hospital_id = payload.get("hospital_id")
    if not token_hospital_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Token has no hospital scope")

    membership = (
        db.query(HospitalMembership)
        .filter(
            HospitalMembership.user_id == user.id,
            HospitalMembership.hospital_id == uuid.UUID(token_hospital_id),
            HospitalMembership.membership_status == MembershipStatus.ACTIVE,
        )
        .first()
    )
    if membership is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No active membership for this hospital")

    hospital = db.get(Hospital, membership.hospital_id)
    if hospital is None or hospital.status != "ACTIVE":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Hospital is not active")

    return AuthContext(user=user, hospital=hospital, role=membership.role.value)


def require_roles(*roles: str):
    def _dependency(ctx: AuthContext = Depends(get_auth_context)) -> AuthContext:
        if roles and ctx.role not in roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient role for this action")
        return ctx

    return _dependency
