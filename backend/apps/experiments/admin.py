from django.contrib import admin
from apps.experiments.models import Scenario, Experiment, ExperimentResult, AgentDecision, AgentMessage, Conflict, AuditLog

@admin.register(Scenario)
class ScenarioAdmin(admin.ModelAdmin):
    list_display = ["id", "code", "name", "created_at"]

@admin.register(Experiment)
class ExperimentAdmin(admin.ModelAdmin):
    list_display = ["id", "name", "method", "status", "started_at", "completed_at"]
    list_filter = ["method", "status"]

@admin.register(ExperimentResult)
class ExperimentResultAdmin(admin.ModelAdmin):
    list_display = ["id", "experiment", "average_waiting_time", "bed_utilization", "safety_violation_rate"]

@admin.register(AgentDecision)
class AgentDecisionAdmin(admin.ModelAdmin):
    list_display = ["id", "agent_type", "patient", "confidence", "status", "created_at"]
    list_filter = ["agent_type", "status"]

@admin.register(AgentMessage)
class AgentMessageAdmin(admin.ModelAdmin):
    list_display = ["id", "sender_agent", "receiver_agent", "message_type", "priority", "timestamp"]

@admin.register(Conflict)
class ConflictAdmin(admin.ModelAdmin):
    list_display = ["id", "conflict_type", "status", "created_at"]

@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ["id", "action", "entity_type", "entity_id", "timestamp"]
