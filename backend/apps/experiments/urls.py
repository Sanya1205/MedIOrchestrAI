from django.urls import path, re_path
from apps.experiments.views import (
    ScenarioListView, ExperimentListCreateView, ExperimentRunView,
    OptimizeAgentPipelineView, AgentDecisionListView, AgentMessageListView, ConflictListView,
    AgentStatusView, AgentActivityView, MessageBusView, NetworkStatusView
)

urlpatterns = [
    re_path(r"^scenarios/?$", ScenarioListView.as_view(), name="scenarios-list"),
    re_path(r"^experiments/?$", ExperimentListCreateView.as_view(), name="experiments-list-create"),
    re_path(r"^experiments/(?P<pk>[0-9a-f-]+)/run/?$", ExperimentRunView.as_view(), name="experiments-run"),
    re_path(r"^agents/optimize/?$", OptimizeAgentPipelineView.as_view(), name="agents-optimize"),
    re_path(r"^agents/decisions/?$", AgentDecisionListView.as_view(), name="agents-decisions"),
    re_path(r"^agents/messages/?$", AgentMessageListView.as_view(), name="agents-messages"),
    re_path(r"^agents/status/?$", AgentStatusView.as_view(), name="agents-status"),
    re_path(r"^agents/activity/?$", AgentActivityView.as_view(), name="agents-activity"),
    re_path(r"^agents/message-bus/?$", MessageBusView.as_view(), name="agents-message-bus"),
    re_path(r"^agents/network-status/?$", NetworkStatusView.as_view(), name="agents-network-status"),
    re_path(r"^conflicts/?$", ConflictListView.as_view(), name="conflicts-list"),
]
