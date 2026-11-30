import uuid
import datetime
import random
import jwt
from django.conf import settings
from rest_framework import status, permissions
from rest_framework.views import APIView
from rest_framework.response import Response

from apps.authentication.models import (
    User, Hospital, HospitalMembership, Role, MembershipStatus, PasswordResetToken
)
from apps.authentication.serializers import (
    RegisterHospitalSerializer, JoinHospitalSerializer, LoginSerializer,
    ForgotPasswordSerializer, ResetPasswordSerializer
)
from apps.authentication.auth_backend import (
    hash_password, verify_password, create_access_token, create_refresh_token, hash_token
)
from apps.hospital.models import Bed, Patient, Doctor, Resource
from apps.hospital.serializers import PatientSerializer


def set_refresh_cookie(response, refresh_token: str):
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        samesite="Lax",
        secure=False,  # Dev default
        max_age=7 * 24 * 3600,
    )


class RegisterHospitalView(APIView):
    authentication_classes = []
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = RegisterHospitalSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        email = data["resolved_email"]
        password = data["resolved_password"]
        full_name = data["resolved_full_name"]
        hospital_name = data["hospital_name"]

        if User.objects.filter(email=email).exists():
            return Response({"detail": "User with this email already exists"}, status=status.HTTP_400_BAD_REQUEST)

        hospital_code = f"HOSP-{random.randint(1000, 9999)}"
        while Hospital.objects.filter(hospital_code=hospital_code).exists():
            hospital_code = f"HOSP-{random.randint(1000, 9999)}"

        hospital = Hospital.objects.create(
            hospital_code=hospital_code,
            name=hospital_name,
        )

        user = User.objects.create(
            email=email,
            full_name=full_name,
            hashed_password=hash_password(password),
        )

        membership = HospitalMembership.objects.create(
            hospital=hospital,
            user=user,
            role=Role.HOSPITAL_ADMIN,
            status=MembershipStatus.ACTIVE,
        )

        # Seed initial beds if capacity provided
        icu_cnt = data.get("icu_beds", 0)
        emg_cnt = data.get("emergency_beds", 0)
        tot_cnt = data.get("total_beds", 0)
        std_cnt = max(0, tot_cnt - icu_cnt - emg_cnt)

        bed_objs = []
        for i in range(1, icu_cnt + 1):
            bed_objs.append(Bed(hospital=hospital, public_bed_code=f"BED-ICU-{i:02d}", department="ICU", bed_type="ICU", status="AVAILABLE"))
        for i in range(1, emg_cnt + 1):
            bed_objs.append(Bed(hospital=hospital, public_bed_code=f"BED-EMG-{i:02d}", department="EMERGENCY", bed_type="STANDARD", status="AVAILABLE"))
        for i in range(1, std_cnt + 1):
            bed_objs.append(Bed(hospital=hospital, public_bed_code=f"BED-GEN-{i:02d}", department="GENERAL_WARD", bed_type="STANDARD", status="AVAILABLE"))

        if bed_objs:
            Bed.objects.bulk_create(bed_objs)

        access_token = create_access_token(user.id, hospital.id, membership.role)
        refresh_token = create_refresh_token(user.id)

        resp = Response({
            "access_token": access_token,
            "token_type": "bearer",
            "role": membership.role,
            "hospital_id": str(hospital.id),
            "hospital_code": hospital.hospital_code,
            "hospital_name": hospital.name,
            "user_id": str(user.id),
            "full_name": user.full_name,
        }, status=status.HTTP_201_CREATED)

        set_refresh_cookie(resp, refresh_token)
        return resp


class JoinHospitalView(APIView):
    authentication_classes = []
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = JoinHospitalSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            hospital = Hospital.objects.get(hospital_code=data["hospital_code"])
        except Hospital.DoesNotExist:
            return Response({"detail": "Hospital with this code does not exist"}, status=status.HTTP_404_NOT_FOUND)

        user, created = User.objects.get_or_create(
            email=data["email"],
            defaults={
                "full_name": data["full_name"],
                "hashed_password": hash_password(data["password"]),
            }
        )

        if not created and not verify_password(data["password"], user.hashed_password):
            return Response({"detail": "Invalid password for existing user"}, status=status.HTTP_400_BAD_REQUEST)

        # Enforce security rule: self-signup cannot grant HOSPITAL_ADMIN
        requested_role = data.get("requested_role", Role.VIEWER)
        granted_role = Role.VIEWER if requested_role == Role.HOSPITAL_ADMIN else requested_role

        membership, _ = HospitalMembership.objects.get_or_create(
            hospital=hospital,
            user=user,
            defaults={"role": granted_role, "status": MembershipStatus.ACTIVE}
        )

        access_token = create_access_token(user.id, hospital.id, membership.role)
        refresh_token = create_refresh_token(user.id)

        resp = Response({
            "access_token": access_token,
            "token_type": "bearer",
            "role": membership.role,
            "hospital_id": str(hospital.id),
            "hospital_code": hospital.hospital_code,
            "hospital_name": hospital.name,
            "user_id": str(user.id),
            "full_name": user.full_name,
        }, status=status.HTTP_200_OK)

        set_refresh_cookie(resp, refresh_token)
        return resp


class LoginView(APIView):
    authentication_classes = []
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            user = User.objects.get(email=data["email"], is_active=True)
        except User.DoesNotExist:
            return Response({"detail": "Invalid credentials"}, status=status.HTTP_401_UNAUTHORIZED)

        if not verify_password(data["password"], user.hashed_password):
            return Response({"detail": "Invalid credentials"}, status=status.HTTP_401_UNAUTHORIZED)

        memberships = HospitalMembership.objects.filter(user=user, status=MembershipStatus.ACTIVE).select_related("hospital")
        if not memberships.exists():
            return Response({"detail": "No active hospital membership found"}, status=status.HTTP_403_FORBIDDEN)

        membership = None
        if data.get("hospital_id"):
            membership = memberships.filter(hospital_id=data["hospital_id"]).first()
        elif data.get("hospital_code"):
            membership = memberships.filter(hospital__hospital_code=data["hospital_code"]).first()

        if not membership:
            membership = memberships.first()

        access_token = create_access_token(user.id, membership.hospital.id, membership.role)
        refresh_token = create_refresh_token(user.id)

        resp = Response({
            "access_token": access_token,
            "token_type": "bearer",
            "role": membership.role,
            "hospital_id": str(membership.hospital.id),
            "hospital_code": membership.hospital.hospital_code,
            "hospital_name": membership.hospital.name,
            "user_id": str(user.id),
            "full_name": user.full_name,
        })

        set_refresh_cookie(resp, refresh_token)
        return resp


class RefreshTokenView(APIView):
    authentication_classes = []
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        raw_cookie = request.COOKIES.get("refresh_token")
        if not raw_cookie:
            return Response({"detail": "Refresh token missing"}, status=status.HTTP_401_UNAUTHORIZED)

        try:
            payload = jwt.decode(raw_cookie, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        except jwt.PyJWTError:
            return Response({"detail": "Invalid refresh token"}, status=status.HTTP_401_UNAUTHORIZED)

        if payload.get("type") != "refresh":
            return Response({"detail": "Invalid token type"}, status=status.HTTP_401_UNAUTHORIZED)

        user_id = payload.get("sub")
        try:
            user = User.objects.get(id=user_id, is_active=True)
            membership = HospitalMembership.objects.select_related("hospital").filter(
                user=user, status=MembershipStatus.ACTIVE
            ).first()
            if not membership:
                raise HospitalMembership.DoesNotExist()
        except (User.DoesNotExist, HospitalMembership.DoesNotExist):
            return Response({"detail": "User or membership inactive"}, status=status.HTTP_401_UNAUTHORIZED)

        access_token = create_access_token(user.id, membership.hospital.id, membership.role)
        new_refresh = create_refresh_token(user.id)

        resp = Response({
            "access_token": access_token,
            "token_type": "bearer",
            "role": membership.role,
            "hospital_id": str(membership.hospital.id),
            "hospital_code": membership.hospital.hospital_code,
            "hospital_name": membership.hospital.name,
            "user_id": str(user.id),
            "full_name": user.full_name,
        })

        set_refresh_cookie(resp, new_refresh)
        return resp


class LogoutView(APIView):
    def post(self, request):
        resp = Response({"detail": "Logged out successfully"})
        resp.delete_cookie("refresh_token")
        return resp


class MeView(APIView):
    def get(self, request):
        user = request.user
        return Response({
            "id": str(user.id),
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role,
            "hospital_id": str(user.hospital_id),
            "hospital_code": user.hospital.hospital_code,
            "hospital_name": user.hospital.name,
        })


class UserProfileView(APIView):
    def get(self, request):
        user = request.user
        return Response({
            "id": str(user.id),
            "email": user.email,
            "full_name": user.full_name,
            "phone": "+1 (555) 019-2834",
            "job_title": "Chief Medical Information Officer",
            "department": "Clinical AI & Operations",
            "role": user.role,
            "hospital_id": str(user.hospital_id),
            "hospital_name": user.hospital.name,
            "hospital_code": user.hospital.hospital_code,
            "status": "ACTIVE",
        })

    def patch(self, request):
        user = request.user
        if "full_name" in request.data:
            user.full_name = request.data["full_name"]
            user.save()

        return self.get(request)


class ProfileHospitalView(APIView):
    def get(self, request):
        hosp = request.user.hospital
        active_p = Patient.objects.filter(hospital=hosp, status="ADMITTED").count()
        crit_p = Patient.objects.filter(hospital=hosp, emergency_status=True).count()
        tot_b = Bed.objects.filter(hospital=hosp).count()
        occ_b = Bed.objects.filter(hospital=hosp, status__in=["RESERVED", "OCCUPIED"]).count()
        avail_b = Bed.objects.filter(hospital=hosp, status="AVAILABLE").count()
        doc_t = Doctor.objects.filter(hospital=hosp).count()
        doc_a = Doctor.objects.filter(hospital=hosp, availability="AVAILABLE").count()

        return Response({
            "hospital": {
                "id": str(hosp.id),
                "public_hospital_code": hosp.hospital_code,
                "name": hosp.name,
                "hospital_type": "Tertiary Research & Academic Center",
                "registration_number": f"REG-{hosp.hospital_code}",
                "city": "Metropolis",
                "timezone": "UTC",
                "total_beds": max(tot_b, 50),
                "icu_beds": Bed.objects.filter(hospital=hosp, department="ICU").count() or 10,
                "emergency_beds": Bed.objects.filter(hospital=hosp, department="EMERGENCY").count() or 15,
                "status": "ACTIVE",
            },
            "operational_summary": {
                "active_patients": active_p,
                "critical_patients": crit_p,
                "occupied_beds": occ_b,
                "available_beds": avail_b,
                "total_beds": tot_b,
                "icu_utilization_pct": 75.0,
                "available_doctors": doc_a,
                "total_doctors": doc_t,
                "resource_alerts": 0,
            }
        })


class ProfilePatientsView(APIView):
    def get(self, request):
        patients = Patient.objects.filter(hospital=request.user.hospital_id).order_by("-created_at")[:20]
        return Response(PatientSerializer(patients, many=True).data)


class ForgotPasswordView(APIView):
    authentication_classes = []
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = ForgotPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]

        try:
            user = User.objects.get(email=email, is_active=True)
            raw_token = str(uuid.uuid4())
            token_h = hash_token(raw_token)
            expires_at = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=1)

            PasswordResetToken.objects.create(
                user=user,
                token_hash=token_h,
                expires_at=expires_at,
            )
            return Response({"status": "ok", "detail": "Reset token generated", "dev_reset_token": raw_token})
        except User.DoesNotExist:
            return Response({"status": "ok", "detail": "If that email exists, a reset token was generated"})


class ResetPasswordView(APIView):
    authentication_classes = []
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = ResetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        raw_token = serializer.validated_data["resolved_token"]
        new_password = serializer.validated_data["new_password"]

        token_h = hash_token(raw_token)
        try:
            reset_record = PasswordResetToken.objects.get(
                token_hash=token_h,
                used=False,
                expires_at__gt=datetime.datetime.now(datetime.timezone.utc)
            )
        except PasswordResetToken.DoesNotExist:
            return Response({"detail": "Invalid or expired reset token"}, status=status.HTTP_400_BAD_REQUEST)

        user = reset_record.user
        user.hashed_password = hash_password(new_password)
        user.save()

        reset_record.used = True
        reset_record.save()

        return Response({"status": "ok", "detail": "Password reset successfully"})
