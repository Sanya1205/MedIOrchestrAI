import io
import pandas as pd
from rest_framework import status, views, permissions, generics
from rest_framework.response import Response
from apps.datasets.models import (
    Dataset, DatasetColumnMapping, DataQualityReport, DataQualityIssue,
    DatasetProblemStatistic, DatasetStatus, SourceType
)
from apps.datasets.serializers import (
    DatasetSerializer, DatasetColumnMappingSerializer, DataQualityReportSerializer,
    DatasetProblemStatisticSerializer
)
from apps.datasets.importers import parse_dataset_file
from apps.datasets.profiling import profile_dataset
from apps.datasets.privacy_scanner import scan_privacy
from apps.datasets.mapping import map_columns
from apps.datasets.validators import validate_dataset_quality
from apps.datasets.services import analyze_dataset_capabilities
from apps.datasets.analysis import analyze_dataset
from apps.hospital.events import broadcast_hospital_event


class DatasetListCreateView(generics.ListCreateAPIView):
    serializer_class = DatasetSerializer

    def get_queryset(self):
        return Dataset.objects.filter(hospital_id=self.request.user.hospital_id).order_by("-created_at")

    def perform_create(self, serializer):
        serializer.save(hospital_id=self.request.user.hospital_id)


class DatasetUploadView(views.APIView):
    def post(self, request):
        file_obj = request.FILES.get("file")
        if not file_obj:
            return Response({"detail": "No file uploaded"}, status=status.HTTP_400_BAD_REQUEST)

        filename = file_obj.name
        source_type = request.data.get("source_type", SourceType.SYNTHETIC)
        description = request.data.get("description", "")
        dataset_name = request.data.get("name", filename.split(".")[0].replace("_", " ").title())
        hospital_id = str(request.user.hospital_id)

        content_bytes = file_obj.read()

        # 1. WebSocket Event: Upload Started
        broadcast_hospital_event(hospital_id, "DATASET_UPLOAD_STARTED", {
            "filename": filename,
            "file_size": len(content_bytes),
            "progress": 10,
            "status": "UPLOADING...",
        })

        # 2. Parse file into DataFrame & validate format
        try:
            broadcast_hospital_event(hospital_id, "DATASET_VALIDATING", {
                "filename": filename,
                "progress": 25,
                "status": "VALIDATING...",
            })

            df, columns, file_format = parse_dataset_file(filename, content_bytes)

        except Exception as e:
            broadcast_hospital_event(hospital_id, "DATASET_PROCESSING_FAILED", {
                "filename": filename,
                "error": str(e),
            })
            return Response({"detail": f"Failed to parse file: {str(e)}"}, status=status.HTTP_400_BAD_REQUEST)

        # 3. WebSocket Event: Analyzing & Profiling
        broadcast_hospital_event(hospital_id, "DATASET_ANALYZING", {
            "filename": filename,
            "progress": 50,
            "status": "ANALYZING DATASET...",
        })

        try:
            # Universal Dataset Analysis (Records, Patients, Problems, Quality, Column Auto-Detection)
            analysis = analyze_dataset(df, content_bytes, filename)

            broadcast_hospital_event(hospital_id, "DATASET_ANALYSIS_PROGRESS", {
                "filename": filename,
                "progress": 75,
                "step": "CALCULATING_PATIENT_STATISTICS",
                "total_records": analysis["total_records"],
                "unique_patients": analysis["unique_patients"],
                "unique_problems": analysis["unique_problems"],
                "status": "GENERATING PROBLEM DISTRIBUTION...",
            })

            # Sample rows for privacy scanner and mappings (avoid huge in-memory dicts)
            sample_rows = df.head(100).where(pd.notnull(df), None).to_dict(orient="records")

            profile = profile_dataset(filename, columns, df, content_bytes)
            privacy = scan_privacy(columns, sample_rows)
            mappings = map_columns(columns, sample_rows)
            quality = validate_dataset_quality(columns, df, mappings)
            capabilities = analyze_dataset_capabilities(mappings)

            broadcast_hospital_event(hospital_id, "DATASET_ANALYSIS_PROGRESS", {
                "filename": filename,
                "progress": 90,
                "step": "SAVING_RESULTS",
                "status": "SAVING RESULTS IN POSTGRESQL...",
            })

            # Sample rows for preview table (first 200 rows)
            preview_rows = df.head(200).where(pd.notnull(df), None).to_dict(orient="records")

            # Create Dataset in PostgreSQL
            dataset = Dataset.objects.create(
                hospital_id=hospital_id,
                name=dataset_name,
                description=description,
                source_type=source_type,
                file_name=filename,
                file_format=file_format,
                file_size=len(content_bytes),
                row_count=analysis["total_records"],
                column_count=analysis["total_columns"],
                total_records=analysis["total_records"],
                unique_patients=analysis["unique_patients"],
                unique_problems=analysis["unique_problems"],
                total_columns=analysis["total_columns"],
                missing_values=analysis["missing_values"],
                duplicate_records=analysis["duplicate_records"],
                detected_columns=analysis["detected_columns"],
                analysis_summary=analysis,
                dataset_hash=profile["dataset_hash"],
                date_range_start=profile["date_range_start"],
                date_range_end=profile["date_range_end"],
                privacy_classification=privacy["classification"],
                quality_score=analysis["data_quality_pct"],
                mapping_configuration={"mappings": mappings},
                preprocessing_configuration={"capabilities": capabilities},
                raw_data=preview_rows,
                status=DatasetStatus.PROFILED,
            )

            # Bulk create DatasetProblemStatistic instances in PostgreSQL
            prob_stat_objs = [
                DatasetProblemStatistic(
                    dataset=dataset,
                    problem=item["problem"],
                    unique_patient_count=item["unique_patient_count"],
                    record_count=item["record_count"],
                    percentage=item["percentage"],
                )
                for item in analysis["problem_distribution"]
            ]
            if prob_stat_objs:
                DatasetProblemStatistic.objects.bulk_create(prob_stat_objs)

            # Bulk create DatasetColumnMapping
            mapping_objs = [
                DatasetColumnMapping(
                    dataset=dataset,
                    source_column=m["source_column"],
                    normalized_field=m["normalized_field"],
                    data_type="string",
                    confidence=m["confidence"],
                    mapping_method=m["mapping_method"],
                    approved=m["approved"],
                )
                for m in mappings
            ]
            DatasetColumnMapping.objects.bulk_create(mapping_objs)

            # Create DataQualityReport
            report = DataQualityReport.objects.create(
                dataset=dataset,
                overall_score=analysis["data_quality_pct"],
                missing_values_pct=analysis["missing_percentage"],
                duplicates_pct=quality["duplicates_pct"],
                invalid_values_pct=quality["invalid_values_pct"],
                summary=quality["summary"],
            )

            issue_objs = [
                DataQualityIssue(
                    report=report,
                    column_name=issue["column_name"],
                    issue_type=issue["issue_type"],
                    description=issue["description"],
                    affected_rows=issue["affected_rows"],
                )
                for issue in quality["issues"]
            ]
            DataQualityIssue.objects.bulk_create(issue_objs)

            # WebSocket Event: Processing Completed
            broadcast_hospital_event(hospital_id, "DATASET_PROCESSING_COMPLETED", {
                "dataset_id": str(dataset.id),
                "filename": filename,
                "total_records": analysis["total_records"],
                "unique_patients": analysis["unique_patients"],
                "unique_problems": analysis["unique_problems"],
                "data_quality_pct": analysis["data_quality_pct"],
                "progress": 100,
                "status": "COMPLETED",
            })

            return Response({
                "success": True,
                "dataset_id": str(dataset.id),
                "filename": filename,
                "dataset": DatasetSerializer(dataset).data,
                "analysis": analysis,
                "profile": profile,
                "privacy": privacy,
                "mappings": mappings,
                "quality": quality,
                "capabilities": capabilities,
            }, status=status.HTTP_201_CREATED)

        except Exception as e:
            broadcast_hospital_event(hospital_id, "DATASET_PROCESSING_FAILED", {
                "filename": filename,
                "error": str(e),
            })
            return Response({"detail": f"Dataset processing error: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class DatasetDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = DatasetSerializer

    def get_queryset(self):
        return Dataset.objects.filter(hospital_id=self.request.user.hospital_id)


class DatasetProfileView(views.APIView):
    def get(self, request, pk):
        try:
            dataset = Dataset.objects.get(pk=pk, hospital_id=request.user.hospital_id)
        except Dataset.DoesNotExist:
            return Response({"detail": "Dataset not found"}, status=status.HTTP_404_NOT_FOUND)

        mappings = list(dataset.column_mappings.values("source_column", "normalized_field", "approved"))
        capabilities = analyze_dataset_capabilities(mappings)

        problem_stats = DatasetProblemStatisticSerializer(dataset.problem_statistics.all(), many=True).data

        return Response({
            "id": str(dataset.id),
            "name": dataset.name,
            "source_type": dataset.source_type,
            "file_name": dataset.file_name,
            "file_format": dataset.file_format,
            "file_size": dataset.file_size,
            "row_count": dataset.row_count,
            "column_count": dataset.column_count,
            "total_records": dataset.total_records or dataset.row_count,
            "unique_patients": dataset.unique_patients,
            "unique_problems": dataset.unique_problems,
            "total_columns": dataset.total_columns or dataset.column_count,
            "missing_values": dataset.missing_values,
            "duplicate_records": dataset.duplicate_records,
            "quality_score": dataset.quality_score,
            "detected_columns": dataset.detected_columns,
            "analysis": dataset.analysis_summary,
            "problem_distribution": problem_stats,
            "privacy_classification": dataset.privacy_classification,
            "capabilities": capabilities,
        })


class DatasetMappingView(views.APIView):
    def get(self, request, pk):
        try:
            dataset = Dataset.objects.get(pk=pk, hospital_id=request.user.hospital_id)
        except Dataset.DoesNotExist:
            return Response({"detail": "Dataset not found"}, status=status.HTTP_404_NOT_FOUND)

        mappings = DatasetColumnMappingSerializer(dataset.column_mappings.all(), many=True).data
        return Response({"dataset_id": str(dataset.id), "mappings": mappings})

    def post(self, request, pk):
        try:
            dataset = Dataset.objects.get(pk=pk, hospital_id=request.user.hospital_id)
        except Dataset.DoesNotExist:
            return Response({"detail": "Dataset not found"}, status=status.HTTP_404_NOT_FOUND)

        updated_mappings = request.data.get("mappings", [])
        for m_data in updated_mappings:
            DatasetColumnMapping.objects.filter(dataset=dataset, source_column=m_data.get("source_column")).update(
                normalized_field=m_data.get("normalized_field", ""),
                approved=m_data.get("approved", True),
                confidence=m_data.get("confidence", 1.0),
                mapping_method="manual",
            )

        dataset.status = DatasetStatus.MAPPED
        dataset.save()

        refreshed_mappings = DatasetColumnMappingSerializer(dataset.column_mappings.all(), many=True).data
        capabilities = analyze_dataset_capabilities(refreshed_mappings)

        return Response({"detail": "Mappings updated", "mappings": refreshed_mappings, "capabilities": capabilities})


class DatasetCapabilitiesView(views.APIView):
    def get(self, request, pk):
        try:
            dataset = Dataset.objects.get(pk=pk, hospital_id=request.user.hospital_id)
        except Dataset.DoesNotExist:
            return Response({"detail": "Dataset not found"}, status=status.HTTP_404_NOT_FOUND)

        mappings = list(dataset.column_mappings.values("source_column", "normalized_field", "approved"))
        capabilities = analyze_dataset_capabilities(mappings)
        return Response({"dataset_id": str(dataset.id), "capabilities": capabilities})


class DatasetPreviewView(views.APIView):
    def get(self, request, pk):
        try:
            dataset = Dataset.objects.get(pk=pk, hospital_id=request.user.hospital_id)
        except Dataset.DoesNotExist:
            return Response({"detail": "Dataset not found"}, status=status.HTTP_404_NOT_FOUND)

        return Response({"dataset_id": str(dataset.id), "raw_data": dataset.raw_data[:50]})
