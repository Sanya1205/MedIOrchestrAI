import hashlib
import datetime
import jwt
from django.conf import settings
from rest_framework import authentication, exceptions
from passlib.context import CryptContext

from apps.authentication.models import User, HospitalMembership, MembershipStatus

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    # Pre-hash with sha256 to support long passwords safely with bcrypt
    sha_hash = hashlib.sha256(password.encode("utf-8")).hexdigest()
    return pwd_context.hash(sha_hash)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    sha_hash = hashlib.sha256(plain_password.encode("utf-8")).hexdigest()
    return pwd_context.verify(sha_hash, hashed_password)


def create_access_token(user_id: str, hospital_id: str, role: str) -> str:
    payload = {
        "sub": str(user_id),
        "hospital_id": str(hospital_id),
        "role": role,
        "exp": datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        "type": "access",
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def create_refresh_token(user_id: str) -> str:
    payload = {
        "sub": str(user_id),
        "exp": datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        "type": "refresh",
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


class AuthenticatedUserWrapper:
    def __init__(self, user: User, membership: HospitalMembership):
        self.user = user
        self.membership = membership
        self.id = user.id
        self.email = user.email
        self.full_name = user.full_name
        self.hospital_id = membership.hospital_id
        self.hospital = membership.hospital
        self.role = membership.role
        self.is_authenticated = True

    @property
    def is_anonymous(self):
        return False


class JWTAuthentication(authentication.BaseAuthentication):
    def authenticate(self, request):
        auth_header = request.headers.get("Authorization")
        if not auth_header:
            return None

        parts = auth_header.split()
        if len(parts) != 2 or parts[0].lower() != "bearer":
            return None

        raw_token = parts[1]
        try:
            payload = jwt.decode(raw_token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        except jwt.PyJWTError:
            raise exceptions.AuthenticationFailed("Invalid or expired token")

        if payload.get("type") != "access":
            raise exceptions.AuthenticationFailed("Invalid token type")

        user_id = payload.get("sub")
        hospital_id = payload.get("hospital_id")

        try:
            user = User.objects.get(id=user_id, is_active=True)
            try:
                membership = HospitalMembership.objects.select_related("hospital").get(
                    user_id=user_id,
                    hospital_id=hospital_id,
                    status=MembershipStatus.ACTIVE,
                )
            except HospitalMembership.DoesNotExist:
                membership = HospitalMembership.objects.select_related("hospital").filter(
                    user_id=user_id,
                    status=MembershipStatus.ACTIVE,
                ).first()
                if not membership:
                    raise exceptions.AuthenticationFailed("User hospital membership not active")
        except User.DoesNotExist:
            raise exceptions.AuthenticationFailed("User not active")

        wrapper = AuthenticatedUserWrapper(user, membership)
        return (wrapper, raw_token)
