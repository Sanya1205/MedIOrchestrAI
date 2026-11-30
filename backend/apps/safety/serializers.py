from rest_framework import serializers
from apps.safety.models import SafetyRule, SafetyDecision


class SafetyRuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = SafetyRule
        fields = ["id", "rule_code", "name", "description", "category", "action_on_trigger", "active", "protected", "trigger_count"]
        read_only_fields = ["id", "protected", "trigger_count"]


class SafetyDecisionSerializer(serializers.ModelSerializer):
    class Meta:
        model = SafetyDecision
        fields = "__all__"
        read_only_fields = ["id", "timestamp"]
