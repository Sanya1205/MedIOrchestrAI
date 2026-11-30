from rest_framework import serializers
from apps.datasets.models import (
    Dataset, DatasetColumnMapping, DataQualityReport, DataQualityIssue, DatasetProblemStatistic
)


class DatasetColumnMappingSerializer(serializers.ModelSerializer):
    class Meta:
        model = DatasetColumnMapping
        fields = ["id", "source_column", "normalized_field", "data_type", "confidence", "mapping_method", "approved"]


class DatasetProblemStatisticSerializer(serializers.ModelSerializer):
    class Meta:
        model = DatasetProblemStatistic
        fields = ["id", "problem", "unique_patient_count", "record_count", "percentage", "created_at"]


class DataQualityIssueSerializer(serializers.ModelSerializer):
    class Meta:
        model = DataQualityIssue
        fields = ["id", "column_name", "issue_type", "description", "affected_rows"]


class DataQualityReportSerializer(serializers.ModelSerializer):
    issues = DataQualityIssueSerializer(many=True, read_only=True)

    class Meta:
        model = DataQualityReport
        fields = ["id", "overall_score", "missing_values_pct", "duplicates_pct", "invalid_values_pct", "summary", "issues", "created_at"]


class DatasetSerializer(serializers.ModelSerializer):
    column_mappings = DatasetColumnMappingSerializer(many=True, read_only=True)
    problem_statistics = DatasetProblemStatisticSerializer(many=True, read_only=True)
    quality_reports = DataQualityReportSerializer(many=True, read_only=True)

    class Meta:
        model = Dataset
        fields = [
            "id", "hospital", "name", "description", "source_type", "file_name",
            "file_format", "file_size", "row_count", "column_count", "total_records",
            "unique_patients", "unique_problems", "total_columns", "missing_values",
            "duplicate_records", "detected_columns", "analysis_summary", "dataset_hash",
            "date_range_start", "date_range_end", "privacy_classification",
            "quality_score", "mapping_configuration", "preprocessing_configuration",
            "dataset_version", "status", "column_mappings", "problem_statistics",
            "quality_reports", "created_at", "updated_at"
        ]
        read_only_fields = ["id", "hospital", "created_at", "updated_at"]
