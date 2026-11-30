import random
import datetime
from django.db import transaction
from django.utils import timezone
from rest_framework import generics, permissions, status, views
from rest_framework.response import Response

from apps.hospital.models import (
    Patient, Doctor, Nurse, StaffSchedule, Bed, Resource,
    PharmacyInventory, Treatment, ResourceUsage, HospitalEvent
)
from apps.hospital.serializers import (
    PatientSerializer, DoctorSerializer, NurseSerializer,
    StaffScheduleSerializer, BedSerializer, ResourceSerializer,
    PharmacyInventorySerializer, TreatmentSerializer, ResourceUsageSerializer,
    HospitalEventSerializer
)
from apps.hospital.events import broadcast_hospital_event
from apps.experiments.models import AgentDecision
from apps.safety.models import SafetyDecision, SafetyRule


class BaseHospitalListCreateView(generics.ListCreateAPIView):
    def get_queryset(self):
        return self.model.objects.filter(hospital_id=self.request.user.hospital_id)

    def perform_create(self, serializer):
        serializer.save(hospital_id=self.request.user.hospital_id)


class BaseHospitalDetailView(generics.RetrieveUpdateDestroyAPIView):
    def get_queryset(self):
        return self.model.objects.filter(hospital_id=self.request.user.hospital_id)


# ── Patients ──────────────────────────────────────────────────────────────────
class PatientListCreateView(BaseHospitalListCreateView):
    model = Patient
    serializer_class = PatientSerializer

    def perform_create(self, serializer):
        code = f"PAT-{random.randint(1000, 9999)}"
        # Auto-compute initial triage severity if vitals present
        data = serializer.validated_data
        spo2 = data.get("spo2") or 98
        hr = data.get("heart_rate") or 75
        sbp = data.get("systolic_bp") or 120
        emg = data.get("emergency_status", False)

        priority = "P3"
        severity = "MODERATE"
        if emg or (spo2 and spo2 < 90) or (hr and (hr > 130 or hr < 45)) or (sbp and sbp < 90):
            priority = "P1"
            severity = "CRITICAL"
            data["emergency_status"] = True
        elif (spo2 and spo2 < 94) or (hr and hr > 110) or (sbp and sbp > 160):
            priority = "P2"
            severity = "HIGH"
        else:
            priority = "P3"
            severity = "LOW"

        patient = serializer.save(
            hospital_id=self.request.user.hospital_id,
            public_patient_code=code,
            priority=priority,
            severity=severity,
        )

        # Broadcast real-time event
        broadcast_hospital_event(
            self.request.user.hospital_id,
            "PATIENT_CREATED",
            PatientSerializer(patient).data,
        )


class PatientDetailView(BaseHospitalDetailView):
    model = Patient
    serializer_class = PatientSerializer

    def perform_update(self, serializer):
        patient = serializer.save()
        broadcast_hospital_event(
            self.request.user.hospital_id,
            "PATIENT_UPDATED",
            PatientSerializer(patient).data,
        )

    def perform_destroy(self, instance):
        p_id = str(instance.id)
        p_code = instance.public_patient_code
        instance.delete()
        broadcast_hospital_event(
            self.request.user.hospital_id,
            "PATIENT_DELETED",
            {"patient_id": p_id, "public_patient_code": p_code},
        )


# ── Triage Execution API ──────────────────────────────────────────────────────
class TriageExecutionView(views.APIView):
    def post(self, request):
        patient_id = request.data.get("patient_id")
        if not patient_id:
            return Response({"detail": "patient_id is required"}, status=status.HTTP_400_BAD_REQUEST)

        patient = Patient.objects.filter(
            id=patient_id,
            hospital_id=request.user.hospital_id,
        ).first()

        if not patient:
            return Response({"detail": "Patient not found"}, status=status.HTTP_404_NOT_FOUND)

        broadcast_hospital_event(
            request.user.hospital_id,
            "TRIAGE_STARTED",
            {"patient_id": str(patient.id), "patient_code": patient.public_patient_code},
        )

        # Calculate ESI Level & Clinical Rationale
        spo2 = patient.spo2 or 98
        hr = patient.heart_rate or 75
        sbp = patient.systolic_bp or 120
        temp = patient.temperature or 37.0
        emg = patient.emergency_status

        factors = []
        esi_level = 3
        severity = "MODERATE"
        priority = "P3"

        if emg or spo2 < 88 or hr > 140 or sbp < 80:
            esi_level = 1
            severity = "CRITICAL"
            priority = "P1"
            factors.append(f"Immediate life threat detected (SpO2: {spo2}%, HR: {hr}, SBP: {sbp})")
        elif spo2 < 92 or hr > 120 or sbp < 90 or temp > 39.5:
            esi_level = 2
            severity = "HIGH"
            priority = "P1"
            factors.append(f"High risk / vital instability (SpO2: {spo2}%, HR: {hr})")
        elif patient.symptoms and any(s in str(patient.symptoms).lower() for s in ["chest", "cardiac", "stroke", "fracture"]):
            esi_level = 3
            severity = "MODERATE"
            priority = "P2"
            factors.append("Multiple diagnostic resources required")
        else:
            esi_level = 4
            severity = "LOW"
            priority = "P3"
            factors.append("Stable vitals, single routine resource anticipated")

        patient.status = "TRIAGED"
        patient.severity = severity
        patient.priority = priority
        patient.save()

        # Log Agent Decision in Database
        AgentDecision.objects.create(
            hospital_id=request.user.hospital_id,
            patient=patient,
            agent_type="TRIAGE",
            proposed_action={"esi_level": esi_level, "priority": priority, "severity": severity},
            decision={"esi_level": esi_level, "priority": priority, "severity": severity},
            confidence=0.96,
            reasoning_summary=f"Triaged patient {patient.public_patient_code} to ESI Level {esi_level} ({severity}).",
            reasons=factors,
            status="APPROVED",
        )

        result_payload = {
            "patient_id": str(patient.id),
            "public_patient_code": patient.public_patient_code,
            "esi_level": esi_level,
            "severity": severity,
            "priority": priority,
            "factors": factors,
            "status": patient.status,
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }

        # Broadcast completion
        broadcast_hospital_event(
            request.user.hospital_id,
            "TRIAGE_COMPLETED",
            result_payload,
        )

        broadcast_hospital_event(
            request.user.hospital_id,
            "AGENT_DECISION",
            {
                "agent_type": "TRIAGE",
                "patient_id": str(patient.id),
                "summary": f"Patient {patient.public_patient_code} -> ESI {esi_level} ({severity})",
                "confidence": 0.96,
                "factors": factors,
            },
        )

        return Response(result_payload, status=status.HTTP_200_OK)


# ── Beds & Atomic Assignment ──────────────────────────────────────────────────
class BedListCreateView(BaseHospitalListCreateView):
    model = Bed
    serializer_class = BedSerializer

    def perform_create(self, serializer):
        dept = serializer.validated_data.get("department", "GENERAL_WARD")
        prefix = "ICU" if dept == "ICU" else "BED"
        code = f"{prefix}-{random.randint(100, 999)}"
        bed = serializer.save(hospital_id=self.request.user.hospital_id, public_bed_code=code)
        broadcast_hospital_event(
            self.request.user.hospital_id,
            "BED_UPDATED",
            BedSerializer(bed).data,
        )


class BedDetailView(BaseHospitalDetailView):
    model = Bed
    serializer_class = BedSerializer

    def perform_update(self, serializer):
        bed = serializer.save()
        broadcast_hospital_event(
            self.request.user.hospital_id,
            "BED_UPDATED",
            BedSerializer(bed).data,
        )


class BedAssignView(views.APIView):
    def post(self, request, pk):
        patient_id = request.data.get("patient_id")
        if not patient_id:
            return Response({"detail": "patient_id is required"}, status=status.HTTP_400_BAD_REQUEST)

        # Atomic transaction with concurrency locking
        with transaction.atomic():
            bed = Bed.objects.select_for_update().filter(
                id=pk,
                hospital_id=request.user.hospital_id,
            ).first()

            if not bed:
                return Response({"detail": "Bed not found"}, status=status.HTTP_404_NOT_FOUND)

            if bed.status != "AVAILABLE":
                return Response(
                    {"detail": f"Bed {bed.public_bed_code} is no longer available (Status: {bed.status})"},
                    status=status.HTTP_409_CONFLICT,
                )

            patient = Patient.objects.select_for_update().filter(
                id=patient_id,
                hospital_id=request.user.hospital_id,
            ).first()

            if not patient:
                return Response({"detail": "Patient not found"}, status=status.HTTP_404_NOT_FOUND)

            # Assign bed
            bed.status = "OCCUPIED"
            bed.reserved_patient = patient
            bed.admission_timestamp = timezone.now()
            bed.save()

            patient.status = "ADMITTED"
            patient.assigned_bed = bed
            patient.save()

            # Record Agent Decision
            AgentDecision.objects.create(
                hospital_id=request.user.hospital_id,
                patient=patient,
                agent_type="BED",
                proposed_action={"bed_id": str(bed.id), "bed_code": bed.public_bed_code},
                decision={"bed_id": str(bed.id), "bed_code": bed.public_bed_code},
                confidence=0.98,
                reasoning_summary=f"Bed {bed.public_bed_code} assigned to Patient {patient.public_patient_code}.",
                reasons=[f"Department match: {bed.department}", f"Patient acuity: {patient.severity}"],
                status="APPROVED",
            )

        payload = {
            "bed_id": str(bed.id),
            "bed_code": bed.public_bed_code,
            "patient_id": str(patient.id),
            "patient_code": patient.public_patient_code,
            "department": bed.department,
            "status": bed.status,
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }

        # Broadcast events
        broadcast_hospital_event(request.user.hospital_id, "BED_ASSIGNED", payload)
        broadcast_hospital_event(request.user.hospital_id, "PATIENT_UPDATED", PatientSerializer(patient).data)
        broadcast_hospital_event(
            request.user.hospital_id,
            "AGENT_DECISION",
            {
                "agent_type": "BED",
                "patient_id": str(patient.id),
                "summary": f"Bed {bed.public_bed_code} allocated to Patient {patient.public_patient_code}",
                "confidence": 0.98,
            },
        )

        return Response(payload, status=status.HTTP_200_OK)


class BedReleaseView(views.APIView):
    def post(self, request, pk):
        with transaction.atomic():
            bed = Bed.objects.select_for_update().filter(
                id=pk,
                hospital_id=request.user.hospital_id,
            ).first()

            if not bed:
                return Response({"detail": "Bed not found"}, status=status.HTTP_404_NOT_FOUND)

            assigned_patient = bed.reserved_patient

            bed.status = "AVAILABLE"
            bed.reserved_patient = None
            bed.admission_timestamp = None
            bed.save()

            if assigned_patient:
                assigned_patient.assigned_bed = None
                assigned_patient.status = "DISCHARGED"
                assigned_patient.departure_timestamp = timezone.now()
                assigned_patient.save()

        payload = {
            "bed_id": str(bed.id),
            "bed_code": bed.public_bed_code,
            "status": "AVAILABLE",
            "released_patient_id": str(assigned_patient.id) if assigned_patient else None,
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }

        broadcast_hospital_event(request.user.hospital_id, "BED_RELEASED", payload)
        if assigned_patient:
            broadcast_hospital_event(request.user.hospital_id, "PATIENT_UPDATED", PatientSerializer(assigned_patient).data)

        return Response(payload, status=status.HTTP_200_OK)


# ── Doctors & Assignment ──────────────────────────────────────────────────────
class DoctorListCreateView(BaseHospitalListCreateView):
    model = Doctor
    serializer_class = DoctorSerializer


class DoctorDetailView(BaseHospitalDetailView):
    model = Doctor
    serializer_class = DoctorSerializer


class DoctorAssignView(views.APIView):
    def post(self, request, pk):
        patient_id = request.data.get("patient_id")
        if not patient_id:
            return Response({"detail": "patient_id is required"}, status=status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():
            doctor = Doctor.objects.select_for_update().filter(
                id=pk,
                hospital_id=request.user.hospital_id,
            ).first()

            if not doctor:
                return Response({"detail": "Doctor not found"}, status=status.HTTP_404_NOT_FOUND)

            patient = Patient.objects.select_for_update().filter(
                id=patient_id,
                hospital_id=request.user.hospital_id,
            ).first()

            if not patient:
                return Response({"detail": "Patient not found"}, status=status.HTTP_404_NOT_FOUND)

            doctor.workload += 1
            if doctor.workload >= doctor.max_workload:
                doctor.availability = "BUSY"
            doctor.save()

            patient.assigned_doctor = doctor
            patient.save()

            # Record Agent Decision
            AgentDecision.objects.create(
                hospital_id=request.user.hospital_id,
                patient=patient,
                agent_type="DOCTOR",
                proposed_action={"doctor_id": str(doctor.id), "doctor_name": doctor.display_name},
                decision={"doctor_id": str(doctor.id), "doctor_name": doctor.display_name},
                confidence=0.95,
                reasoning_summary=f"Assigned Dr. {doctor.display_name} ({doctor.specialty}) to Patient {patient.public_patient_code}.",
                status="APPROVED",
            )

        payload = {
            "doctor_id": str(doctor.id),
            "doctor_name": doctor.display_name,
            "specialty": doctor.specialty,
            "workload": doctor.workload,
            "patient_id": str(patient.id),
            "patient_code": patient.public_patient_code,
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }

        broadcast_hospital_event(request.user.hospital_id, "DOCTOR_ASSIGNED", payload)
        broadcast_hospital_event(request.user.hospital_id, "DOCTOR_STATUS_CHANGED", DoctorSerializer(doctor).data)
        broadcast_hospital_event(request.user.hospital_id, "PATIENT_UPDATED", PatientSerializer(patient).data)

        return Response(payload, status=status.HTTP_200_OK)


# ── Nurses ────────────────────────────────────────────────────────────────────
class NurseListCreateView(BaseHospitalListCreateView):
    model = Nurse
    serializer_class = NurseSerializer


class NurseDetailView(BaseHospitalDetailView):
    model = Nurse
    serializer_class = NurseSerializer


# ── Resources & Reservation ───────────────────────────────────────────────────
class ResourceListCreateView(BaseHospitalListCreateView):
    model = Resource
    serializer_class = ResourceSerializer


class ResourceDetailView(BaseHospitalDetailView):
    model = Resource
    serializer_class = ResourceSerializer


class ResourceReserveView(views.APIView):
    def post(self, request, pk):
        quantity = int(request.data.get("quantity", 1))
        patient_id = request.data.get("patient_id")
        reason = request.data.get("reason", "Clinical treatment")

        with transaction.atomic():
            res = Resource.objects.select_for_update().filter(
                id=pk,
                hospital_id=request.user.hospital_id,
            ).first()

            if not res:
                return Response({"detail": "Resource not found"}, status=status.HTTP_404_NOT_FOUND)

            if res.available_quantity < quantity:
                return Response(
                    {"detail": f"Insufficient {res.resource_type} available ({res.available_quantity} available, {quantity} requested)"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            res.available_quantity -= quantity
            res.reserved_quantity += quantity

            # Check critical threshold
            is_critical = res.available_quantity <= res.critical_threshold
            if is_critical:
                res.status = "CRITICAL"
            res.save()

            if patient_id:
                patient = Patient.objects.filter(id=patient_id, hospital_id=request.user.hospital_id).first()
                if patient:
                    ResourceUsage.objects.create(
                        hospital_id=request.user.hospital_id,
                        resource=res,
                        patient=patient,
                        department=res.department,
                        quantity_used=quantity,
                        usage_reason=reason,
                    )

            # Record Agent Decision
            AgentDecision.objects.create(
                hospital_id=request.user.hospital_id,
                agent_type="RESOURCE",
                proposed_action={"resource": res.resource_type, "quantity": quantity},
                decision={"resource": res.resource_type, "quantity": quantity},
                confidence=0.97,
                reasoning_summary=f"Reserved {quantity}x {res.resource_type}. ({res.available_quantity} remaining).",
                status="APPROVED",
            )

        payload = ResourceSerializer(res).data

        broadcast_hospital_event(request.user.hospital_id, "RESOURCE_RESERVED", {
            "resource_id": str(res.id),
            "resource_type": res.resource_type,
            "quantity_reserved": quantity,
            "available_quantity": res.available_quantity,
        })
        broadcast_hospital_event(request.user.hospital_id, "RESOURCE_UPDATED", payload)

        if is_critical:
            # Emit safety alert
            alert_payload = {
                "id": f"ALERT-{random.randint(1000, 9999)}",
                "severity": "CRITICAL",
                "rule_name": f"{res.resource_type} Reserve Depleted",
                "message": f"Critical inventory alert: {res.resource_type} has only {res.available_quantity} units remaining.",
                "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            }
            broadcast_hospital_event(request.user.hospital_id, "RESOURCE_CRITICAL", alert_payload)
            broadcast_hospital_event(request.user.hospital_id, "SAFETY_ALERT", alert_payload)

        return Response(payload, status=status.HTTP_200_OK)


# ── Staff Schedules & Pharmacy ────────────────────────────────────────────────
class StaffScheduleListCreateView(BaseHospitalListCreateView):
    model = StaffSchedule
    serializer_class = StaffScheduleSerializer


class PharmacyInventoryListCreateView(BaseHospitalListCreateView):
    model = PharmacyInventory
    serializer_class = PharmacyInventorySerializer


# ── Live Hospital Command Center Overview Telemetry ───────────────────────────
class HospitalOverviewView(views.APIView):
    def get(self, request):
        h_id = request.user.hospital_id

        patients = Patient.objects.filter(hospital_id=h_id)
        beds = Bed.objects.filter(hospital_id=h_id)
        doctors = Doctor.objects.filter(hospital_id=h_id)
        nurses = Nurse.objects.filter(hospital_id=h_id)
        resources = Resource.objects.filter(hospital_id=h_id)

        active_patients = patients.exclude(status="DISCHARGED").count()
        critical_cases = patients.filter(severity="CRITICAL").exclude(status="DISCHARGED").count()
        high_cases = patients.filter(severity="HIGH").exclude(status="DISCHARGED").count()

        total_beds = beds.count()
        available_beds = beds.filter(status="AVAILABLE").count()
        occupied_beds = beds.filter(status="OCCUPIED").count()
        icu_available = beds.filter(status="AVAILABLE", bed_type="ICU").count()

        total_doctors = doctors.count()
        active_doctors = doctors.filter(availability__in=["AVAILABLE", "BUSY"]).count()
        total_nurses = nurses.count()

        res_total = sum(r.total_quantity for r in resources) or 1
        res_avail = sum(r.available_quantity for r in resources)
        res_capacity_pct = round((res_avail / res_total) * 100, 1)

        return Response({
            "active_patients": active_patients,
            "critical_cases": critical_cases,
            "high_cases": high_cases,
            "total_beds": total_beds,
            "available_beds": available_beds,
            "occupied_beds": occupied_beds,
            "icu_available": icu_available,
            "total_doctors": total_doctors,
            "active_doctors": active_doctors,
            "total_nurses": total_nurses,
            "resource_capacity_pct": res_capacity_pct,
            "system_status": "OPERATIONAL",
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }, status=status.HTTP_200_OK)
