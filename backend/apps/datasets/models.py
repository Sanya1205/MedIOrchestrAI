import uuid
from django.db import models
from django.utils import timezone
from apps.authentication.models import Hospital


class SourceType(models.TextChoices):
    SYNTHETIC = "SYNTHETIC", "Synthetic"
    PUBLIC = "PUBLIC", "Public Healthcare"
    DE_IDENTIFIED_REAL = "DE_IDENTIFIED_REAL", "De-Identified Real Hospital"
    RESEARCH = "RESEARCH", "Research Dataset"
    CUSTOM = "CUSTOM", "Custom Healthcare Dataset"


class PrivacyClassification(models.TextChoices):
    SYNTHETIC = "SYNTHETIC", "Synthetic"
    PUBLIC = "PUBLIC", "Public"
    DE_IDENTIFIED = "DE_IDENTIFIED", "De-Identified"
    POTENTIALLY_SENSITIVE = "POTENTIALLY_SENSITIVE", "Potentially Sensitive"
    UNKNOWN = "UNKNOWN", "Unknown"


class DatasetStatus(models.TextChoices):
    UPLOADED = "UPLOADED", "Uploaded"
    PROFILED = "PROFILED", "Profiled"
    MAPPED = "MAPPED", "Mapped"
    VALIDATED = "VALIDATED", "Validated"
    ERROR = "ERROR", "Error"


class Dataset(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE, related_name="datasets")
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True, default="")
    source_type = models.CharField(max_length=50, choices=SourceType.choices, default=SourceType.SYNTHETIC)
    file_name = models.CharField(max_length=255)
    file_format = models.CharField(max_length=50)
    file_size = models.BigIntegerField(default=0)
    row_count = models.IntegerField(default=0)
    column_count = models.IntegerField(default=0)
    total_records = models.IntegerField(default=0)
    unique_patients = models.IntegerField(null=True, blank=True)
    unique_problems = models.IntegerField(null=True, blank=True)
    total_columns = models.IntegerField(default=0)
    missing_values = models.IntegerField(default=0)
    duplicate_records = models.IntegerField(default=0)
    detected_columns = models.JSONField(default=dict, blank=True)
    analysis_summary = models.JSONField(default=dict, blank=True)
    dataset_hash = models.CharField(max_length=64, blank=True, default="")
    date_range_start = models.DateTimeField(null=True, blank=True)
    date_range_end = models.DateTimeField(null=True, blank=True)
    privacy_classification = models.CharField(
        max_length=50, choices=PrivacyClassification.choices, default=PrivacyClassification.UNKNOWN
    )
    quality_score = models.FloatField(default=100.0)
    mapping_configuration = models.JSONField(default=dict, blank=True)
    preprocessing_configuration = models.JSONField(default=dict, blank=True)
    raw_data = models.JSONField(default=list, blank=True)
    dataset_version = models.IntegerField(default=1)
    status = models.CharField(max_length=50, choices=DatasetStatus.choices, default=DatasetStatus.UPLOADED)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} v{self.dataset_version} ({self.source_type})"


class DatasetProblemStatistic(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    dataset = models.ForeignKey(Dataset, on_delete=models.CASCADE, related_name="problem_statistics")
    problem = models.CharField(max_length=255)
    unique_patient_count = models.IntegerField(default=0)
    record_count = models.IntegerField(default=0)
    percentage = models.FloatField(default=0.0)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-unique_patient_count", "-record_count"]

    def __str__(self):
        return f"{self.dataset.name}: {self.problem} ({self.unique_patient_count} patients, {self.percentage}%)"


class DatasetColumnMapping(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    dataset = models.ForeignKey(Dataset, on_delete=models.CASCADE, related_name="column_mappings")
    source_column = models.CharField(max_length=255)
    normalized_field = models.CharField(max_length=255, blank=True, default="")
    data_type = models.CharField(max_length=50, default="string")
    confidence = models.FloatField(default=1.0)
    mapping_method = models.CharField(max_length=50, default="manual")
    approved = models.BooleanField(default=False)

    class Meta:
        unique_together = ("dataset", "source_column")

    def __str__(self):
        return f"{self.source_column} -> {self.normalized_field} ({self.confidence:.0%})"


class DataQualityReport(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    dataset = models.ForeignKey(Dataset, on_delete=models.CASCADE, related_name="quality_reports")
    overall_score = models.FloatField(default=100.0)
    missing_values_pct = models.FloatField(default=0.0)
    duplicates_pct = models.FloatField(default=0.0)
    invalid_values_pct = models.FloatField(default=0.0)
    summary = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"Quality Report {self.dataset.name}: {self.overall_score:.1f}%"


class DataQualityIssue(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    report = models.ForeignKey(DataQualityReport, on_delete=models.CASCADE, related_name="issues")
    column_name = models.CharField(max_length=255)
    issue_type = models.CharField(max_length=100)
    description = models.TextField()
    affected_rows = models.IntegerField(default=0)

    def __str__(self):
        return f"[{self.issue_type}] {self.column_name}: {self.affected_rows} rows"
