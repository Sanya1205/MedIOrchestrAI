import uuid
from django.db import models
from django.utils import timezone
from apps.authentication.models import Hospital
from apps.datasets.models import Dataset


class PatientStatus(models.TextChoices):
    WAITING = "WAITING", "Waiting"
    TRIAGED = "TRIAGED", "Triaged"
    ADMITTED = "ADMITTED", "Admitted"
    DISCHARGED = "DISCHARGED", "Discharged"


class BedStatus(models.TextChoices):
    AVAILABLE = "AVAILABLE", "Available"
    RESERVED = "RESERVED", "Reserved"
    OCCUPIED = "OCCUPIED", "Occupied"
    CLEANING = "CLEANING", "Cleaning"
    MAINTENANCE = "MAINTENANCE", "Maintenance"


class Patient(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE, related_name="patients")
    dataset = models.ForeignKey(Dataset, on_delete=models.SET_NULL, null=True, blank=True, related_name="patients")
    external_patient_id = models.CharField(max_length=255, blank=True, default="")
    public_patient_code = models.CharField(max_length=50, blank=True, default="")

    age = models.IntegerField(null=True, blank=True)
    gender = models.CharField(max_length=50, blank=True, default="")
    department = models.CharField(max_length=100, default="GENERAL_WARD")
    arrival_mode = models.CharField(max_length=100, blank=True, default="WALK_IN")
    arrival_timestamp = models.DateTimeField(default=timezone.now)
    departure_timestamp = models.DateTimeField(null=True, blank=True)

    heart_rate = models.IntegerField(null=True, blank=True)
    spo2 = models.IntegerField(null=True, blank=True)
    systolic_bp = models.IntegerField(null=True, blank=True)
    diastolic_bp = models.IntegerField(null=True, blank=True)
    temperature = models.FloatField(null=True, blank=True)

    emergency_status = models.BooleanField(default=False)
    severity = models.CharField(max_length=50, blank=True, default="")
    severity_score = models.FloatField(null=True, blank=True)
    priority = models.CharField(max_length=20, null=True, blank=True)
    symptoms = models.JSONField(default=list, blank=True)
    diagnosis = models.CharField(max_length=255, blank=True, default="")
    treatment_duration = models.IntegerField(null=True, blank=True)
    synthetic_record = models.BooleanField(default=False)

    status = models.CharField(max_length=50, choices=PatientStatus.choices, default=PatientStatus.WAITING)
    assigned_bed = models.ForeignKey("Bed", on_delete=models.SET_NULL, null=True, blank=True, related_name="patients_assigned")
    assigned_doctor = models.ForeignKey("Doctor", on_delete=models.SET_NULL, null=True, blank=True, related_name="patients_assigned")

    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Patient {self.public_patient_code or self.id} ({self.department})"


class Doctor(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE, related_name="doctors")
    dataset = models.ForeignKey(Dataset, on_delete=models.SET_NULL, null=True, blank=True, related_name="doctors")
    external_doctor_id = models.CharField(max_length=255, blank=True, default="")
    display_name = models.CharField(max_length=255)
    specialty = models.CharField(max_length=100)
    department = models.CharField(max_length=100, default="GENERAL_WARD")
    max_workload = models.IntegerField(default=6)
    workload = models.IntegerField(default=0)
    availability = models.CharField(max_length=50, default="AVAILABLE")
    shift_start = models.CharField(max_length=20, default="08:00")
    shift_end = models.CharField(max_length=20, default="20:00")
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"Dr. {self.display_name} ({self.specialty})"


class Nurse(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE, related_name="nurses")
    dataset = models.ForeignKey(Dataset, on_delete=models.SET_NULL, null=True, blank=True, related_name="nurses")
    external_nurse_id = models.CharField(max_length=255, blank=True, default="")
    name = models.CharField(max_length=255)
    department = models.CharField(max_length=100)
    specialization = models.CharField(max_length=100, blank=True, default="")
    max_workload = models.IntegerField(default=10)
    current_workload = models.IntegerField(default=0)
    availability_status = models.CharField(max_length=50, default="AVAILABLE")
    shift_start = models.CharField(max_length=20, default="08:00")
    shift_end = models.CharField(max_length=20, default="20:00")
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"Nurse {self.name} ({self.department})"


class StaffSchedule(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE, related_name="schedules")
    dataset = models.ForeignKey(Dataset, on_delete=models.SET_NULL, null=True, blank=True, related_name="schedules")
    staff_type = models.CharField(max_length=50, default="DOCTOR")
    staff_id = models.CharField(max_length=255)
    department = models.CharField(max_length=100)
    shift_date = models.DateField(default=timezone.now)
    shift_start = models.CharField(max_length=20, default="08:00")
    shift_end = models.CharField(max_length=20, default="20:00")
    scheduled_hours = models.FloatField(default=12.0)
    availability = models.BooleanField(default=True)
    workload_limit = models.IntegerField(default=10)

    def __str__(self):
        return f"Schedule {self.staff_type} {self.staff_id} on {self.shift_date}"


class Bed(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE, related_name="beds")
    dataset = models.ForeignKey(Dataset, on_delete=models.SET_NULL, null=True, blank=True, related_name="beds")
    external_bed_id = models.CharField(max_length=255, blank=True, default="")
    public_bed_code = models.CharField(max_length=50)
    department = models.CharField(max_length=100)
    ward = models.CharField(max_length=100, blank=True, default="")
    bed_type = models.CharField(max_length=50, default="STANDARD")
    status = models.CharField(max_length=50, choices=BedStatus.choices, default=BedStatus.AVAILABLE)
    reserved_patient = models.ForeignKey(Patient, on_delete=models.SET_NULL, null=True, blank=True, related_name="reserved_beds")
    admission_timestamp = models.DateTimeField(null=True, blank=True)
    expected_discharge_timestamp = models.DateTimeField(null=True, blank=True)
    isolation_required = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"Bed {self.public_bed_code} ({self.department})"


class Resource(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE, related_name="resources")
    dataset = models.ForeignKey(Dataset, on_delete=models.SET_NULL, null=True, blank=True, related_name="resources")
    external_resource_id = models.CharField(max_length=255, blank=True, default="")
    resource_type = models.CharField(max_length=100)
    department = models.CharField(max_length=100, blank=True, default="HOSPITAL_WIDE")
    total_quantity = models.IntegerField(default=10)
    available_quantity = models.IntegerField(default=10)
    reserved_quantity = models.IntegerField(default=0)
    consumed_quantity = models.IntegerField(default=0)
    critical_threshold = models.IntegerField(default=3)
    reorder_level = models.IntegerField(default=5)
    unit = models.CharField(max_length=50, default="units")
    status = models.CharField(max_length=50, default="NOMINAL")
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Resource {self.resource_type}: {self.available_quantity}/{self.total_quantity}"


class PharmacyInventory(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE, related_name="pharmacy_inventories")
    dataset = models.ForeignKey(Dataset, on_delete=models.SET_NULL, null=True, blank=True, related_name="pharmacy_inventories")
    medicine_name = models.CharField(max_length=255)
    medicine_category = models.CharField(max_length=100, blank=True, default="")
    total_quantity = models.IntegerField(default=100)
    available_quantity = models.IntegerField(default=100)
    reserved_quantity = models.IntegerField(default=0)
    consumed_quantity = models.IntegerField(default=0)
    reorder_level = models.IntegerField(default=20)
    critical_threshold = models.IntegerField(default=10)
    expiry_date = models.DateField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)


class Treatment(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE, related_name="treatments")
    dataset = models.ForeignKey(Dataset, on_delete=models.SET_NULL, null=True, blank=True, related_name="treatments")
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name="treatments")
    doctor = models.ForeignKey(Doctor, on_delete=models.SET_NULL, null=True, blank=True, related_name="treatments")
    department = models.CharField(max_length=100)
    treatment_type = models.CharField(max_length=100)
    treatment_start = models.DateTimeField(default=timezone.now)
    treatment_end = models.DateTimeField(null=True, blank=True)
    treatment_duration = models.IntegerField(null=True, blank=True)
    treatment_status = models.CharField(max_length=50, default="IN_PROGRESS")
    resource_required = models.CharField(max_length=100, blank=True, default="")
    emergency = models.BooleanField(default=False)


class ResourceUsage(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE, related_name="resource_usages")
    dataset = models.ForeignKey(Dataset, on_delete=models.SET_NULL, null=True, blank=True, related_name="resource_usages")
    resource = models.ForeignKey(Resource, on_delete=models.CASCADE, related_name="usages")
    patient = models.ForeignKey(Patient, on_delete=models.SET_NULL, null=True, blank=True, related_name="resource_usages")
    department = models.CharField(max_length=100)
    quantity_used = models.IntegerField(default=1)
    usage_reason = models.TextField(blank=True, default="")
    timestamp = models.DateTimeField(default=timezone.now)


class HospitalEvent(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE, related_name="events")
    dataset = models.ForeignKey(Dataset, on_delete=models.SET_NULL, null=True, blank=True, related_name="events")
    timestamp = models.DateTimeField(default=timezone.now)
    event_type = models.CharField(max_length=100)
    department = models.CharField(max_length=100, blank=True, default="")
    patient_arrivals = models.IntegerField(default=0)
    emergency_arrivals = models.IntegerField(default=0)
    available_beds = models.IntegerField(default=0)
    available_icu_beds = models.IntegerField(default=0)
    available_doctors = models.IntegerField(default=0)
    available_nurses = models.IntegerField(default=0)
    oxygen_available = models.IntegerField(default=0)
    ventilators_available = models.IntegerField(default=0)
    resource_demand = models.IntegerField(default=0)
