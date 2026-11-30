from rest_framework import generics, views, status
from rest_framework.response import Response
from apps.experiments.models import (
    Scenario, Experiment, ExperimentResult, AgentDecision, AgentMessage, Conflict
)
from apps.experiments.serializers import (
    ScenarioSerializer, ExperimentSerializer, ExperimentResultSerializer,
    AgentDecisionSerializer, AgentMessageSerializer, ConflictSerializer
)
from apps.experiments.services import run_full_assessment, execute_experiment
from apps.hospital.models import Patient
from apps.simulation.scenarios import SCENARIOS


def ensure_default_scenarios(hospital_id):
    for code, sc_data in SCENARIOS.items():
        Scenario.objects.get_or_create(
            code=code,
            defaults={
                "name": sc_data["name"],
                "description": sc_data["description"],
                "configuration": sc_data,
                "hospital_id": hospital_id,
            }
        )


class ScenarioListView(generics.ListAPIView):
    serializer_class = ScenarioSerializer

    def get_queryset(self):
        ensure_default_scenarios(self.request.user.hospital_id)
        return Scenario.objects.all().order_by("code")


class ExperimentListCreateView(generics.ListCreateAPIView):
    serializer_class = ExperimentSerializer

    def get_queryset(self):
        return Experiment.objects.filter(hospital_id=self.request.user.hospital_id).order_by("-created_at")

    def perform_create(self, serializer):
        serializer.save(hospital_id=self.request.user.hospital_id)


class ExperimentRunView(views.APIView):
    def post(self, request, pk):
        try:
            experiment = Experiment.objects.get(pk=pk, hospital_id=request.user.hospital_id)
        except Experiment.DoesNotExist:
            return Response({"detail": "Experiment not found"}, status=status.HTTP_404_NOT_FOUND)

        result = execute_experiment(experiment)
        return Response({
            "experiment": ExperimentSerializer(experiment).data,
            "result": ExperimentResultSerializer(result).data
        })


class OptimizeAgentPipelineView(views.APIView):
    def post(self, request):
        patient_id = request.data.get("patient_id")
        if not patient_id:
            # Re-assess all waiting patients
            waiting_patients = Patient.objects.filter(hospital_id=request.user.hospital_id, status="WAITING")
            reassessed = 0
            for p in waiting_patients:
                run_full_assessment(hospital_id=request.user.hospital_id, patient=p, user_id=request.user.id)
                reassessed += 1
            return Response({
                "patients_reassessed": reassessed,
                "newly_admitted": Patient.objects.filter(hospital_id=request.user.hospital_id, status="ADMITTED").count(),
                "still_waiting": Patient.objects.filter(hospital_id=request.user.hospital_id, status="WAITING").count(),
            })

        try:
            patient = Patient.objects.get(pk=patient_id, hospital_id=request.user.hospital_id)
        except Patient.DoesNotExist:
            return Response({"detail": "Patient not found"}, status=status.HTTP_404_NOT_FOUND)

        result = run_full_assessment(
            hospital_id=request.user.hospital_id,
            patient=patient,
            user_id=request.user.id,
        )

        return Response({
            "patient_id": str(patient.id),
            "status": patient.status,
            "priority": patient.priority,
            "decisions": AgentDecisionSerializer(result["decisions"], many=True).data,
            "conflicts": result["conflicts"],
            "safety_events": result["safety_events"],
        })


class AgentDecisionListView(generics.ListAPIView):
    serializer_class = AgentDecisionSerializer

    def get_queryset(self):
        return AgentDecision.objects.filter(hospital_id=self.request.user.hospital_id).order_by("-created_at")


class AgentActivityView(views.APIView):
    def get(self, request):
        limit = int(request.query_params.get("limit", 20))
        decisions = AgentDecision.objects.filter(hospital_id=request.user.hospital_id).order_by("-created_at")[:limit]
        return Response(AgentDecisionSerializer(decisions, many=True).data)


class AgentStatusView(views.APIView):
    def get(self, request):
        agent_types = ["TRIAGE", "BED", "DOCTOR", "RESOURCE", "COORDINATOR"]
        agents_out = []
        for atype in agent_types:
            dec_cnt = AgentDecision.objects.filter(hospital_id=request.user.hospital_id, agent_type=atype).count()
            last_dec = AgentDecision.objects.filter(hospital_id=request.user.hospital_id, agent_type=atype).order_by("-created_at").first()
            agents_out.append({
                "agent_type": atype,
                "online": True,
                "decisions_total": dec_cnt,
                "last_decision_at": last_dec.created_at.isoformat() if last_dec else None,
                "last_confidence": last_dec.confidence if last_dec else 0.95,
            })

        return Response({
            "agents_active": 5,
            "agents_total": 5,
            "agents": agents_out,
        })


class MessageBusView(views.APIView):
    def get(self, request):
        limit = int(request.query_params.get("limit", 20))
        decisions = AgentDecision.objects.filter(hospital_id=request.user.hospital_id).order_by("-created_at")[:limit]
        messages = [
            {
                "id": str(d.id),
                "created_at": d.created_at.isoformat(),
                "sender": d.agent_type,
                "receiver": "COORDINATOR" if d.agent_type != "COORDINATOR" else "ALL",
                "payload": str(d.proposed_action),
                "patient_code": d.patient.public_patient_code if d.patient else "PAT-00",
                "priority": d.patient.priority if d.patient else "P2",
                "status": d.status,
                "confidence": d.confidence,
            }
            for d in decisions
        ]
        return Response({"messages": messages})


class NetworkStatusView(views.APIView):
    def get(self, request):
        hosp_id = request.user.hospital_id
        total_dec = AgentDecision.objects.filter(hospital_id=hosp_id).count()
        return Response({
            "coordinator": {"trust_score": 98.5, "resolved_pct": 100.0},
            "agents": [
                {"agent_type": "TRIAGE", "load_pct": 15, "caption": "Active", "decisions_total": total_dec},
                {"agent_type": "BED", "load_pct": 22, "caption": "Active", "decisions_total": total_dec},
                {"agent_type": "DOCTOR", "load_pct": 18, "caption": "Active", "decisions_total": total_dec},
                {"agent_type": "RESOURCE", "load_pct": 12, "caption": "Active", "decisions_total": total_dec},
            ]
        })


class AgentMessageListView(generics.ListAPIView):
    serializer_class = AgentMessageSerializer

    def get_queryset(self):
        return AgentMessage.objects.filter(hospital_id=self.request.user.hospital_id).order_by("-timestamp")


class ConflictListView(generics.ListAPIView):
    serializer_class = ConflictSerializer

    def get_queryset(self):
        return Conflict.objects.filter(hospital_id=self.request.user.hospital_id).order_by("-created_at")
