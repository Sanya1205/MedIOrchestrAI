import random
import datetime
from rest_framework import views, permissions, status
from rest_framework.response import Response

from apps.hospital.models import Patient, Bed, Doctor, Resource, HospitalEvent
from apps.hospital.serializers import PatientSerializer, BedSerializer
from apps.hospital.events import broadcast_hospital_event
from apps.experiments.models import AgentDecision

# Global in-memory simulation state registry per hospital
SIMULATION_REGISTRY = {}


def get_hospital_sim(hospital_id):
    h_str = str(hospital_id)
    if h_str not in SIMULATION_REGISTRY:
        SIMULATION_REGISTRY[h_str] = {
            "status": "IDLE",
            "sim_time": datetime.datetime(2026, 8, 29, 8, 0, 0),
            "speed": 1.0,
            "ticks": 0,
            "events_count": 0,
        }
    return SIMULATION_REGISTRY[h_str]


class SimulationStatusView(views.APIView):
    def get(self, request):
        h_id = request.user.hospital_id
        sim = get_hospital_sim(h_id)

        active_patients = Patient.objects.filter(hospital_id=h_id).exclude(status="DISCHARGED").count()
        total_beds = Bed.objects.filter(hospital_id=h_id).count()
        occupied_beds = Bed.objects.filter(hospital_id=h_id, status="OCCUPIED").count()
        bed_util = round((occupied_beds / max(1, total_beds)) * 100, 1)

        return Response({
            "status": sim["status"],
            "simulation_time": sim["sim_time"].strftime("%H:%M:%S"),
            "simulation_date": sim["sim_time"].strftime("%Y-%m-%d"),
            "speed": sim["speed"],
            "ticks": sim["ticks"],
            "events_processed": sim["events_count"],
            "active_patients": active_patients,
            "bed_utilization_pct": bed_util,
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }, status=status.HTTP_200_OK)


class SimulationStartView(views.APIView):
    def post(self, request):
        h_id = request.user.hospital_id
        sim = get_hospital_sim(h_id)
        speed = float(request.data.get("speed", sim["speed"]))

        sim["status"] = "RUNNING"
        sim["speed"] = speed

        payload = {
            "status": "RUNNING",
            "speed": speed,
            "simulation_time": sim["sim_time"].strftime("%H:%M:%S"),
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }

        broadcast_hospital_event(h_id, "SIMULATION_STARTED", payload)
        return Response(payload, status=status.HTTP_200_OK)


class SimulationPauseView(views.APIView):
    def post(self, request):
        h_id = request.user.hospital_id
        sim = get_hospital_sim(h_id)

        sim["status"] = "PAUSED"

        payload = {
            "status": "PAUSED",
            "simulation_time": sim["sim_time"].strftime("%H:%M:%S"),
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }

        broadcast_hospital_event(h_id, "SIMULATION_PAUSED", payload)
        return Response(payload, status=status.HTTP_200_OK)


class SimulationResetView(views.APIView):
    def post(self, request):
        h_id = request.user.hospital_id
        sim = get_hospital_sim(h_id)

        sim["status"] = "IDLE"
        sim["sim_time"] = datetime.datetime(2026, 8, 29, 8, 0, 0)
        sim["ticks"] = 0
        sim["events_count"] = 0

        payload = {
            "status": "IDLE",
            "simulation_time": "08:00:00",
            "ticks": 0,
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }

        broadcast_hospital_event(h_id, "SIMULATION_RESET", payload)
        return Response(payload, status=status.HTTP_200_OK)


class SimulationTickView(views.APIView):
    def post(self, request):
        h_id = request.user.hospital_id
        sim = get_hospital_sim(h_id)

        sim["ticks"] += 1
        sim["sim_time"] += datetime.timedelta(seconds=int(60 * sim.get("speed", 1.0)))
        sim["events_count"] += 1

        actions_taken = []

        # ── 1. REAL-TIME VITALS TELEMETRY STREAM FOR ACTIVE PATIENTS ──
        active_patients = list(Patient.objects.filter(hospital_id=h_id).exclude(status="DISCHARGED")[:15])
        for p in active_patients:
            # Slight natural physiological fluctuation
            hr_delta = random.choice([-2, -1, 0, 1, 2])
            spo2_delta = random.choice([-1, 0, 1]) if random.random() < 0.3 else 0

            new_hr = max(55, min(160, (p.heart_rate or 80) + hr_delta))
            new_spo2 = max(82, min(100, (p.spo2 or 98) + spo2_delta))

            if new_hr != p.heart_rate or new_spo2 != p.spo2:
                p.heart_rate = new_hr
                p.spo2 = new_spo2
                p.save(update_fields=["heart_rate", "spo2"])

                broadcast_hospital_event(h_id, "PATIENT_VITALS_UPDATED", {
                    "patient_id": str(p.id),
                    "patient_code": p.public_patient_code,
                    "heart_rate": new_hr,
                    "spo2": new_spo2,
                    "systolic_bp": p.systolic_bp,
                })

        # ── 2. AUTONOMOUS TRIAGE AGENT FOR WAITING PATIENTS ──
        waiting_patients = Patient.objects.filter(hospital_id=h_id, status="WAITING")[:2]
        for wp in waiting_patients:
            # Calculate clinical ESI
            is_critical = (wp.spo2 and wp.spo2 < 90) or (wp.heart_rate and wp.heart_rate > 130) or wp.emergency_status
            if is_critical:
                wp.priority = "P1"
                wp.severity = "CRITICAL"
            elif (wp.spo2 and wp.spo2 < 94) or (wp.heart_rate and wp.heart_rate > 110):
                wp.priority = "P2"
                wp.severity = "HIGH"
            else:
                wp.priority = "P3"
                wp.severity = "MODERATE"

            wp.status = "TRIAGED"
            wp.save()

            actions_taken.append(f"AI Triage: {wp.public_patient_code} scored {wp.priority} ({wp.severity})")

            AgentDecision.objects.create(
                hospital_id=h_id,
                patient=wp,
                agent_type="TRIAGE",
                proposed_action={"severity": wp.severity, "priority": wp.priority},
                decision={"severity": wp.severity, "priority": wp.priority},
                confidence=0.96,
                reasoning_summary=f"Autonomous Triage scored {wp.public_patient_code} as {wp.priority} ({wp.severity}).",
                status="APPROVED",
            )

            broadcast_hospital_event(h_id, "TRIAGE_COMPLETED", {
                "patient_id": str(wp.id),
                "patient_code": wp.public_patient_code,
                "priority": wp.priority,
                "severity": wp.severity,
                "status": "TRIAGED",
            })
            broadcast_hospital_event(h_id, "AGENT_DECISION", {
                "agent_type": "TRIAGE",
                "patient_id": str(wp.id),
                "patient_code": wp.public_patient_code,
                "summary": f"Evaluated patient vitals (SpO2: {wp.spo2}%, HR: {wp.heart_rate} bpm) -> {wp.priority} {wp.severity}",
                "confidence": 0.96,
            })

        # ── 3. AUTONOMOUS BED ALLOCATION AGENT ──
        unassigned_triaged = Patient.objects.filter(hospital_id=h_id, status="TRIAGED", assigned_bed__isnull=True).first()
        if unassigned_triaged:
            preferred_type = "ICU" if unassigned_triaged.priority in ("P1", "P2") else None
            avail_bed = None
            if preferred_type:
                avail_bed = Bed.objects.filter(hospital_id=h_id, status="AVAILABLE", bed_type=preferred_type).first()
            if not avail_bed:
                avail_bed = Bed.objects.filter(hospital_id=h_id, status="AVAILABLE").first()

            if avail_bed:
                avail_bed.status = "OCCUPIED"
                avail_bed.reserved_patient = unassigned_triaged
                avail_bed.admission_timestamp = datetime.datetime.now(datetime.timezone.utc)
                avail_bed.save()

                unassigned_triaged.status = "ADMITTED"
                unassigned_triaged.assigned_bed = avail_bed
                unassigned_triaged.save()

                actions_taken.append(f"Bed Agent: Assigned {avail_bed.public_bed_code} to {unassigned_triaged.public_patient_code}")

                AgentDecision.objects.create(
                    hospital_id=h_id,
                    patient=unassigned_triaged,
                    agent_type="BED",
                    proposed_action={"bed": avail_bed.public_bed_code},
                    decision={"bed": avail_bed.public_bed_code},
                    confidence=0.98,
                    reasoning_summary=f"Autonomous Bed Allocation assigned {avail_bed.public_bed_code} to {unassigned_triaged.public_patient_code}.",
                    status="APPROVED",
                )

                broadcast_hospital_event(h_id, "BED_ASSIGNED", {
                    "bed_id": str(avail_bed.id),
                    "bed_code": avail_bed.public_bed_code,
                    "patient_id": str(unassigned_triaged.id),
                    "patient_code": unassigned_triaged.public_patient_code,
                    "status": "OCCUPIED",
                })
                broadcast_hospital_event(h_id, "PATIENT_UPDATED", PatientSerializer(unassigned_triaged).data)
                broadcast_hospital_event(h_id, "AGENT_DECISION", {
                    "agent_type": "BED",
                    "patient_id": str(unassigned_triaged.id),
                    "patient_code": unassigned_triaged.public_patient_code,
                    "summary": f"Matched {unassigned_triaged.public_patient_code} ({unassigned_triaged.priority}) with Bed {avail_bed.public_bed_code}",
                    "confidence": 0.98,
                })

        # ── 4. SIMULATED PATIENT INTAKE ARRIVALS (45% probability per tick) ──
        total_waiting_or_admitted = Patient.objects.filter(hospital_id=h_id).exclude(status="DISCHARGED").count()
        if total_waiting_or_admitted < 25 and random.random() < 0.45:
            is_emergency = random.random() < 0.3
            dept = "ICU" if is_emergency else random.choice(["EMERGENCY", "GENERAL_WARD", "SURGERY"])
            spo2 = random.randint(85, 92) if is_emergency else random.randint(95, 99)
            hr = random.randint(115, 148) if is_emergency else random.randint(68, 92)
            sbp = random.randint(85, 160)
            dbp = random.randint(55, 95)
            temp = round(random.uniform(36.6, 39.1), 1)

            complaints = [
                ["chest pain", "shortness of breath"],
                ["severe abdominal pain", "nausea"],
                ["dizziness", "hypotension"],
                ["high fever", "productive cough"],
                ["acute fracture", "trauma"],
                ["arrhythmia", "palpitations"],
            ]
            symptoms = random.choice(complaints)

            p_code = f"PAT-{random.randint(1000, 9999)}"
            patient = Patient.objects.create(
                hospital_id=h_id,
                public_patient_code=p_code,
                age=random.randint(19, 84),
                gender=random.choice(["M", "F"]),
                department=dept,
                heart_rate=hr,
                spo2=spo2,
                systolic_bp=sbp,
                diastolic_bp=dbp,
                temperature=temp,
                emergency_status=is_emergency,
                severity="CRITICAL" if is_emergency else "MODERATE",
                priority="P1" if is_emergency else "P3",
                symptoms=symptoms,
                status="WAITING",
            )

            actions_taken.append(f"Patient Arrival: {p_code} ({dept}, SpO2: {spo2}%, HR: {hr})")

            broadcast_hospital_event(
                h_id,
                "PATIENT_CREATED",
                PatientSerializer(patient).data,
            )

        # ── 5. DISCHARGE SIMULATION (15% probability if beds occupied) ──
        occupied_beds = Bed.objects.filter(hospital_id=h_id, status="OCCUPIED", reserved_patient__isnull=False)
        if occupied_beds.count() > 4 and random.random() < 0.18:
            discharged_bed = occupied_beds.first()
            p_to_discharge = discharged_bed.reserved_patient

            discharged_bed.status = "AVAILABLE"
            discharged_bed.reserved_patient = None
            discharged_bed.save()

            if p_to_discharge:
                p_to_discharge.status = "DISCHARGED"
                p_to_discharge.assigned_bed = None
                p_to_discharge.save()

                actions_taken.append(f"Discharged patient {p_to_discharge.public_patient_code} from {discharged_bed.public_bed_code}")

                broadcast_hospital_event(h_id, "BED_RELEASED", {
                    "bed_id": str(discharged_bed.id),
                    "bed_code": discharged_bed.public_bed_code,
                    "status": "AVAILABLE",
                })
                broadcast_hospital_event(h_id, "PATIENT_UPDATED", PatientSerializer(p_to_discharge).data)

        tick_payload = {
            "tick": sim["ticks"],
            "simulation_time": sim["sim_time"].strftime("%H:%M:%S"),
            "actions_taken": actions_taken,
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }

        broadcast_hospital_event(h_id, "SIMULATION_TICK", tick_payload)
        return Response(tick_payload, status=status.HTTP_200_OK)
