from django.urls import re_path
from apps.agents.views import AgentListView, AgentDetailView, AgentActivityFeedView

urlpatterns = [
    re_path(r"^agents/?$", AgentListView.as_view(), name="agent-list"),
    re_path(r"^agents/activity/?$", AgentActivityFeedView.as_view(), name="agent-activity"),
    re_path(r"^agents/(?P<pk>[a-zA-Z0-9_-]+)/?$", AgentDetailView.as_view(), name="agent-detail"),
]
