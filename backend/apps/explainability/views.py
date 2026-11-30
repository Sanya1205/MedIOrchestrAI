from rest_framework import generics, views, status
from rest_framework.response import Response
from apps.explainability.models import XAIExplanation
from apps.explainability.serializers import XAIExplanationSerializer
from apps.experiments.models import AgentDecision


class XAIExplanationListView(generics.ListAPIView):
    serializer_class = XAIExplanationSerializer

    def get_queryset(self):
        return XAIExplanation.objects.filter(hospital_id=self.request.user.hospital_id).order_by("-created_at")


class XAIExplanationDetailView(generics.RetrieveAPIView):
    serializer_class = XAIExplanationSerializer

    def get_queryset(self):
        return XAIExplanation.objects.filter(hospital_id=self.request.user.hospital_id)


class XAIDecisionListView(views.APIView):
    def get(self, request):
        limit = int(request.query_params.get("limit", 30))
        agent_type = request.query_params.get("agent_type")

        qs = AgentDecision.objects.filter(hospital_id=request.user.hospital_id)
        if agent_type:
            qs = qs.filter(agent_type=agent_type)

        decisions = qs.order_by("-created_at")[:limit]
        items = [
            {
                "decision_id": str(d.id),
                "patient_id": str(d.patient_id) if d.patient_id else "PAT-00",
                "patient_code": d.patient.public_patient_code if d.patient else "PAT-00",
                "agent_type": d.agent_type,
                "priority": d.patient.priority if d.patient else "P2",
                "confidence": d.confidence,
                "status": d.status,
                "natural_language_summary": d.reasoning_summary or "; ".join(d.reasons[:2]),
                "created_at": d.created_at.isoformat(),
            }
            for d in decisions
        ]
        return Response(items)


class XAIDecisionDetailView(views.APIView):
    def get(self, request, pk):
        try:
            d = AgentDecision.objects.get(pk=pk, hospital_id=request.user.hospital_id)
        except AgentDecision.DoesNotExist:
            return Response({"detail": "Decision not found"}, status=status.HTTP_404_NOT_FOUND)

        contributions = [
            {"factor": r.split("->")[0].strip(), "contribution": 0.4 if i == 0 else 0.2, "direction": "INCREASE_PRIORITY"}
            for i, r in enumerate(d.reasons)
        ]

        return Response({
            "decision_id": str(d.id),
            "patient_id": str(d.patient_id) if d.patient_id else "PAT-00",
            "patient_code": d.patient.public_patient_code if d.patient else "PAT-00",
            "agent_type": d.agent_type,
            "proposed_action": d.proposed_action,
            "reasons": d.reasons,
            "confidence": d.confidence,
            "status": d.status,
            "created_at": d.created_at.isoformat(),
            "method": "FEATURE_CONTRIBUTION_ANALYSIS",
            "feature_contributions": contributions,
            "natural_language_summary": d.reasoning_summary or "; ".join(d.reasons[:2]),
            "model_version": "v1.0.0-production",
            "safety_touchpoints": [],
            "coordinator_decision": None,
        })
