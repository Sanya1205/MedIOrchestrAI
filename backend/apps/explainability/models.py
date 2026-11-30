import uuid
from django.db import models
from django.utils import timezone
from apps.authentication.models import Hospital
from apps.hospital.models import Patient


class XAIExplanation(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE, related_name="explanations")
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, null=True, blank=True, related_name="explanations")
    decision_id = models.UUIDField(null=True, blank=True)
    method = models.CharField(max_length=50, default="RULE_BASED_FACTORS")
    feature_contributions = models.JSONField(default=list, blank=True)
    natural_language_summary = models.TextField()
    model_version = models.CharField(max_length=50, default="prototype-v1")
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"Explanation ({self.method}) for Patient {self.patient_id}"
