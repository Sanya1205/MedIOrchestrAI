from rest_framework import serializers
from apps.hospital.models import (
    Patient, Doctor, Nurse, StaffSchedule, Bed, Resource,
    PharmacyInventory, Treatment, ResourceUsage, HospitalEvent
)


class PatientSerializer(serializers.ModelSerializer):
    class Meta:
        model = Patient
        fields = "__all__"
        read_only_fields = ["id", "hospital", "created_at", "updated_at"]


class DoctorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Doctor
        fields = "__all__"
        read_only_fields = ["id", "hospital", "created_at"]


class NurseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Nurse
        fields = "__all__"
        read_only_fields = ["id", "hospital", "created_at"]


class StaffScheduleSerializer(serializers.ModelSerializer):
    class Meta:
        model = StaffSchedule
        fields = "__all__"
        read_only_fields = ["id", "hospital"]


class BedSerializer(serializers.ModelSerializer):
    class Meta:
        model = Bed
        fields = "__all__"
        read_only_fields = ["id", "hospital", "created_at"]


class ResourceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Resource
        fields = "__all__"
        read_only_fields = ["id", "hospital", "updated_at"]


class PharmacyInventorySerializer(serializers.ModelSerializer):
    class Meta:
        model = PharmacyInventory
        fields = "__all__"
        read_only_fields = ["id", "hospital", "updated_at"]


class TreatmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Treatment
        fields = "__all__"
        read_only_fields = ["id", "hospital"]


class ResourceUsageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ResourceUsage
        fields = "__all__"
        read_only_fields = ["id", "hospital"]


class HospitalEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = HospitalEvent
        fields = "__all__"
        read_only_fields = ["id", "hospital"]
