import uuid
from django.db import models
from django.utils import timezone
from apps.authentication.models import Hospital, User
from apps.datasets.models import Dataset
from apps.hospital.models import Patient


class ExperimentMethod(models.TextChoices):
    RULE_BASED = "RULE_BASED", "Rule-Based System"
    INDEPENDENT_AGENTS = "INDEPENDENT_AGENTS", "Independent Agents"
    PROPOSED_MULTI_AGENT = "PROPOSED_MULTI_AGENT", "Coordinated Multi-Agent System"


class ExperimentStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    RUNNING = "RUNNING", "Running"
    COMPLETED = "COMPLETED", "Completed"
    FAILED = "FAILED", "Failed"


class Scenario(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE, related_name="scenarios", null=True, blank=True)
    name = models.CharField(max_length=255)
    code = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True, default="")
    configuration = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"Scenario {self.name} ({self.code})"


class Experiment(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE, related_name="experiments")
    dataset = models.ForeignKey(Dataset, on_delete=models.SET_NULL, null=True, blank=True, related_name="experiments")
    scenario = models.ForeignKey(Scenario, on_delete=models.SET_NULL, null=True, blank=True, related_name="experiments")
    name = models.CharField(max_length=255)
    method = models.CharField(max_length=50, choices=ExperimentMethod.choices, default=ExperimentMethod.PROPOSED_MULTI_AGENT)
    random_seed = models.IntegerField(default=42)
    configuration = models.JSONField(default=dict, blank=True)
    selected_agents = models.JSONField(default=list, blank=True)
    preprocessing = models.JSONField(default=dict, blank=True)
    status = models.CharField(max_length=50, choices=ExperimentStatus.choices, default=ExperimentStatus.PENDING)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"Experiment {self.name} ({self.method})"


class ExperimentResult(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    experiment = models.OneToOneField(Experiment, on_delete=models.CASCADE, related_name="result")
    average_waiting_time = models.CharField(max_length=100, default="N/A")
    bed_utilization = models.CharField(max_length=100, default="N/A")
    resource_utilization = models.CharField(max_length=100, default="N/A")
    emergency_response_accuracy = models.CharField(max_length=100, default="N/A")
    conflict_resolution_rate = models.CharField(max_length=100, default="N/A")
    staff_utilization = models.CharField(max_length=100, default="N/A")
    safety_violation_rate = models.CharField(max_length=100, default="N/A")
    average_rl_reward = models.CharField(max_length=100, default="N/A")
    patient_throughput = models.CharField(max_length=100, default="N/A")
    metrics_data = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"Result for Experiment {self.experiment.name}"


class AgentDecision(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE, related_name="agent_decisions")
    experiment = models.ForeignKey(Experiment, on_delete=models.SET_NULL, null=True, blank=True, related_name="agent_decisions")
    patient = models.ForeignKey(Patient, on_delete=models.SET_NULL, null=True, blank=True, related_name="agent_decisions")
    agent_type = models.CharField(max_length=50)  # TRIAGE, BED, DOCTOR, RESOURCE, COORDINATOR
    input_snapshot = models.JSONField(default=dict, blank=True)
    proposed_action = models.JSONField(default=dict, blank=True)
    decision = models.JSONField(default=dict, blank=True, null=True)
    decision_status = models.CharField(max_length=50, default="APPROVED")
    confidence = models.FloatField(default=0.9)
    reasoning_summary = models.TextField(blank=True, default="")
    reasons = models.JSONField(default=list, blank=True)
    status = models.CharField(max_length=50, default="APPROVED")
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.agent_type} Decision for Patient {self.patient_id}"


class AgentMessage(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE, related_name="agent_messages")
    experiment = models.ForeignKey(Experiment, on_delete=models.SET_NULL, null=True, blank=True, related_name="agent_messages")
    sender_agent = models.CharField(max_length=50)
    receiver_agent = models.CharField(max_length=50)
    message_type = models.CharField(max_length=100)
    payload = models.JSONField(default=dict, blank=True)
    priority = models.CharField(max_length=20, default="NORMAL")
    timestamp = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.sender_agent} -> {self.receiver_agent}: {self.message_type}"


class Conflict(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE, related_name="conflicts")
    conflict_type = models.CharField(max_length=100, default="BED_CONTENTION")
    competing_requests = models.JSONField(default=list, blank=True)
    resolution = models.JSONField(default=dict, blank=True)
    status = models.CharField(max_length=50, default="ACTIVE")
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"Conflict [{self.conflict_type}] ({self.status})"


class AuditLog(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE, related_name="audit_logs")
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="audit_logs")
    action = models.CharField(max_length=100)
    entity_type = models.CharField(max_length=100)
    entity_id = models.CharField(max_length=255)
    log_metadata = models.JSONField(default=dict, blank=True)
    timestamp = models.DateTimeField(default=timezone.now)
