from rest_framework import serializers
from apps.authentication.models import User, Hospital, HospitalMembership, Role


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "email", "full_name", "created_at"]


class HospitalSerializer(serializers.ModelSerializer):
    class Meta:
        model = Hospital
        fields = ["id", "hospital_code", "name", "created_at"]


class RegisterHospitalSerializer(serializers.Serializer):
    email = serializers.EmailField(required=False)
    admin_email = serializers.EmailField(required=False)
    password = serializers.CharField(required=False, min_length=8)
    admin_password = serializers.CharField(required=False, min_length=8)
    full_name = serializers.CharField(required=False, max_length=255)
    admin_full_name = serializers.CharField(required=False, max_length=255)
    hospital_name = serializers.CharField(max_length=255)
    hospital_type = serializers.CharField(required=False, allow_blank=True, default="")
    registration_number = serializers.CharField(required=False, allow_blank=True, default="")
    city = serializers.CharField(required=False, allow_blank=True, default="")
    timezone = serializers.CharField(required=False, allow_blank=True, default="")
    total_beds = serializers.IntegerField(required=False, default=0)
    icu_beds = serializers.IntegerField(required=False, default=0)
    emergency_beds = serializers.IntegerField(required=False, default=0)

    def validate(self, data):
        email = data.get("admin_email") or data.get("email")
        password = data.get("admin_password") or data.get("password")
        full_name = data.get("admin_full_name") or data.get("full_name")

        if not email:
            raise serializers.ValidationError({"email": "Email is required"})
        if not password or len(password) < 8:
            raise serializers.ValidationError({"password": "Password must be at least 8 characters"})
        if not full_name:
            raise serializers.ValidationError({"full_name": "Full name is required"})

        data["resolved_email"] = email
        data["resolved_password"] = password
        data["resolved_full_name"] = full_name
        return data


class JoinHospitalSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(min_length=8)
    full_name = serializers.CharField(max_length=255)
    hospital_code = serializers.CharField(max_length=50)
    requested_role = serializers.CharField(default=Role.VIEWER)


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField()
    hospital_code = serializers.CharField(required=False, allow_blank=True)
    hospital_id = serializers.UUIDField(required=False)


class ForgotPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField()
    hospital_code = serializers.CharField(required=False, allow_blank=True)


class ResetPasswordSerializer(serializers.Serializer):
    token = serializers.CharField(required=False, allow_blank=True)
    reset_token = serializers.CharField(required=False, allow_blank=True)
    new_password = serializers.CharField(min_length=8)

    def validate(self, data):
        token = data.get("reset_token") or data.get("token")
        if not token:
            raise serializers.ValidationError({"reset_token": "Token is required"})
        data["resolved_token"] = token
        return data
