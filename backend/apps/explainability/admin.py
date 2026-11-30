from django.contrib import admin
from apps.explainability.models import XAIExplanation

@admin.register(XAIExplanation)
class XAIExplanationAdmin(admin.ModelAdmin):
    list_display = ["id", "patient", "method", "model_version", "created_at"]
    list_filter = ["method"]
