from django.contrib import admin
from apps.safety.models import SafetyRule, SafetyDecision

@admin.register(SafetyRule)
class SafetyRuleAdmin(admin.ModelAdmin):
    list_display = ["id", "rule_code", "name", "category", "action_on_trigger", "active", "protected", "trigger_count"]
    list_filter = ["category", "active", "protected"]
    search_fields = ["rule_code", "name"]

@admin.register(SafetyDecision)
class SafetyDecisionAdmin(admin.ModelAdmin):
    list_display = ["id", "rule_name", "patient", "action_taken", "stage", "severity", "timestamp"]
    list_filter = ["action_taken", "stage", "severity"]
