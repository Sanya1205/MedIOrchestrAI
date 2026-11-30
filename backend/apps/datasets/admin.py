from django.contrib import admin
from apps.datasets.models import Dataset, DatasetColumnMapping, DataQualityReport, DataQualityIssue

@admin.register(Dataset)
class DatasetAdmin(admin.ModelAdmin):
    list_display = ["id", "name", "source_type", "file_name", "file_format", "row_count", "column_count", "privacy_classification", "quality_score", "status", "created_at"]
    list_filter = ["source_type", "privacy_classification", "status", "file_format"]
    search_fields = ["name", "file_name", "dataset_hash"]

@admin.register(DatasetColumnMapping)
class DatasetColumnMappingAdmin(admin.ModelAdmin):
    list_display = ["id", "dataset", "source_column", "normalized_field", "confidence", "mapping_method", "approved"]
    list_filter = ["approved", "mapping_method"]
    search_fields = ["source_column", "normalized_field"]

@admin.register(DataQualityReport)
class DataQualityReportAdmin(admin.ModelAdmin):
    list_display = ["id", "dataset", "overall_score", "missing_values_pct", "duplicates_pct", "invalid_values_pct", "created_at"]
