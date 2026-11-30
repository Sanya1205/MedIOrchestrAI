import urllib.parse
import jwt
from django.conf import settings
from channels.db import database_sync_to_async
from django.contrib.auth.models import AnonymousUser
from apps.authentication.models import User, HospitalMembership, MembershipStatus
from apps.authentication.auth_backend import AuthenticatedUserWrapper


@database_sync_to_async
def get_user_from_token(token_str: str):
    if not token_str:
        return None, None, None

    try:
        payload = jwt.decode(
            token_str,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
        if payload.get("type") != "access":
            return None, None, None

        user_id = payload.get("sub")
        hospital_id = payload.get("hospital_id")
        if not user_id or not hospital_id:
            return None, None, None

        user = User.objects.filter(id=user_id, is_active=True).first()
        if not user:
            return None, None, None

        membership = HospitalMembership.objects.filter(
            user=user,
            hospital_id=hospital_id,
            status=MembershipStatus.ACTIVE,
        ).select_related("hospital").first()

        if not membership:
            return None, None, None

        auth_user = AuthenticatedUserWrapper(user, membership)
        return auth_user, str(hospital_id), membership.role

    except Exception:
        return None, None, None


class JWTAuthMiddleware:
    """
    Custom Channels middleware for JWT authentication via query string or headers.
    """
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        token = None

        # 1. Check query string
        query_string = scope.get("query_string", b"").decode("utf-8")
        if query_string:
            params = urllib.parse.parse_qs(query_string)
            if "token" in params and params["token"]:
                token = params["token"][0]

        # 2. Check headers
        if not token:
            for name, value in scope.get("headers", []):
                if name == b"authorization":
                    auth_header = value.decode("utf-8")
                    if auth_header.startswith("Bearer "):
                        token = auth_header.split(" ")[1]
                        break

        auth_user, hospital_id, role = await get_user_from_token(token)

        scope["user"] = auth_user or AnonymousUser()
        scope["hospital_id"] = hospital_id
        scope["role"] = role

        return await self.app(scope, receive, send)


def JWTAuthMiddlewareStack(app):
    return JWTAuthMiddleware(app)
