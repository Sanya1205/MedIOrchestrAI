import uuid
from django.db import models
from django.utils import timezone
from apps.authentication.models import Hospital
from apps.hospital.models import Patient


class SafetyRule(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE, related_name="safety_rules", null=True, blank=True)
    rule_code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True, default="")
    category = models.CharField(max_length=100, default="CLINICAL_SAFETY")
    action_on_trigger = models.CharField(max_length=50, default="OVERRIDE")
    active = models.BooleanField(default=True)
    protected = models.BooleanField(default=False)
    trigger_count = models.IntegerField(default=0)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"[{self.rule_code}] {self.name} ({'Active' if self.active else 'Disabled'})"


class SafetyDecision(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE, related_name="safety_decisions")
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, null=True, blank=True, related_name="safety_decisions")
    rule = models.ForeignKey(SafetyRule, on_delete=models.SET_NULL, null=True, blank=True, related_name="decisions")
    rule_name = models.CharField(max_length=255)
    proposed_action = models.JSONField(default=dict, blank=True)
    final_action = models.JSONField(default=dict, blank=True)
    original_decision = models.JSONField(default=dict, blank=True)
    final_decision = models.JSONField(default=dict, blank=True)
    action_taken = models.CharField(max_length=50, default="OVERRIDDEN")  # ALLOWED, MODIFIED, REJECTED, ESCALATED
    event_type = models.CharField(max_length=50, default="OVERRIDDEN")
    reason = models.TextField()
    stage = models.CharField(max_length=50, default="TRIAGE")
    severity = models.CharField(max_length=50, default="HIGH")
    timestamp = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"SafetyDecision {self.rule_name} on {self.patient}"
