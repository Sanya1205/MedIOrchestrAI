from rest_framework import serializers
from apps.experiments.models import (
    Scenario, Experiment, ExperimentResult, AgentDecision, AgentMessage, Conflict, AuditLog
)
from apps.datasets.models import Dataset


class ScenarioSerializer(serializers.ModelSerializer):
    class Meta:
        model = Scenario
        fields = "__all__"
        read_only_fields = ["id", "created_at"]


class ExperimentResultSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExperimentResult
        fields = "__all__"
        read_only_fields = ["id", "created_at"]


class ExperimentSerializer(serializers.ModelSerializer):
    dataset_id = serializers.UUIDField(required=False, allow_null=True, write_only=True)
    scenario_id = serializers.UUIDField(required=False, allow_null=True, write_only=True)
    result = ExperimentResultSerializer(read_only=True)

    class Meta:
        model = Experiment
        fields = [
            "id", "hospital", "dataset", "dataset_id", "scenario", "scenario_id", "name", "method",
            "random_seed", "configuration", "selected_agents", "preprocessing",
            "status", "started_at", "completed_at", "result", "created_at"
        ]
        read_only_fields = ["id", "hospital", "status", "started_at", "completed_at", "created_at"]

    def create(self, validated_data):
        dataset_id = validated_data.pop("dataset_id", None)
        scenario_id = validated_data.pop("scenario_id", None)

        if dataset_id:
            validated_data["dataset_id"] = dataset_id
        if scenario_id:
            validated_data["scenario_id"] = scenario_id

        return super().create(validated_data)


class AgentDecisionSerializer(serializers.ModelSerializer):
    class Meta:
        model = AgentDecision
        fields = "__all__"
        read_only_fields = ["id", "created_at"]


class AgentMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = AgentMessage
        fields = "__all__"
        read_only_fields = ["id", "timestamp"]


class ConflictSerializer(serializers.ModelSerializer):
    class Meta:
        model = Conflict
        fields = "__all__"
        read_only_fields = ["id", "created_at"]


class AuditLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditLog
        fields = "__all__"
        read_only_fields = ["id", "timestamp"]
