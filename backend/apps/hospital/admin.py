from django.contrib import admin
from apps.hospital.models import Patient, Doctor, Nurse, StaffSchedule, Bed, Resource, PharmacyInventory, Treatment, ResourceUsage, HospitalEvent

@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = ["id", "public_patient_code", "department", "age", "gender", "severity_score", "priority", "status", "created_at"]
    list_filter = ["department", "status", "priority", "emergency_status"]
    search_fields = ["public_patient_code", "external_patient_id"]

@admin.register(Doctor)
class DoctorAdmin(admin.ModelAdmin):
    list_display = ["id", "display_name", "specialty", "department", "workload", "max_workload", "availability"]
    list_filter = ["specialty", "department", "availability"]
    search_fields = ["display_name"]

@admin.register(Nurse)
class NurseAdmin(admin.ModelAdmin):
    list_display = ["id", "name", "department", "specialization", "current_workload", "max_workload", "availability_status"]

@admin.register(Bed)
class BedAdmin(admin.ModelAdmin):
    list_display = ["id", "public_bed_code", "department", "bed_type", "status"]
    list_filter = ["department", "bed_type", "status"]
    search_fields = ["public_bed_code"]

@admin.register(Resource)
class ResourceAdmin(admin.ModelAdmin):
    list_display = ["id", "resource_type", "department", "available_quantity", "total_quantity", "critical_threshold", "status"]
    list_filter = ["resource_type", "status"]
