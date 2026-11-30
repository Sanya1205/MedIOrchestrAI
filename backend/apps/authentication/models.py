import uuid
from django.db import models
from django.utils import timezone


class Hospital(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    hospital_code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=255)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} ({self.hospital_code})"


class User(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True)
    full_name = models.CharField(max_length=255)
    hashed_password = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.email


class Role(models.TextChoices):
    HOSPITAL_ADMIN = "HOSPITAL_ADMIN", "Hospital Admin"
    OPERATIONS_MANAGER = "OPERATIONS_MANAGER", "Operations Manager"
    RESEARCHER = "RESEARCHER", "Researcher"
    CLINICAL_REVIEWER = "CLINICAL_REVIEWER", "Clinical Reviewer"
    DATA_MANAGER = "DATA_MANAGER", "Data Manager"
    VIEWER = "VIEWER", "Viewer"


class MembershipStatus(models.TextChoices):
    ACTIVE = "ACTIVE", "Active"
    INACTIVE = "INACTIVE", "Inactive"
    PENDING = "PENDING", "Pending"


class HospitalMembership(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE, related_name="memberships")
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="memberships")
    role = models.CharField(max_length=50, choices=Role.choices, default=Role.VIEWER)
    status = models.CharField(max_length=50, choices=MembershipStatus.choices, default=MembershipStatus.ACTIVE)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        unique_together = ("hospital", "user")

    def __str__(self):
        return f"{self.user.email} - {self.hospital.name} ({self.role})"


class PasswordResetToken(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="reset_tokens")
    token_hash = models.CharField(max_length=255)
    expires_at = models.DateTimeField()
    used = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)
