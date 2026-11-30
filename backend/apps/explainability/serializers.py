from rest_framework import serializers
from apps.explainability.models import XAIExplanation


class XAIExplanationSerializer(serializers.ModelSerializer):
    class Meta:
        model = XAIExplanation
        fields = ["id", "patient", "decision_id", "method", "feature_contributions", "natural_language_summary", "model_version", "created_at"]
