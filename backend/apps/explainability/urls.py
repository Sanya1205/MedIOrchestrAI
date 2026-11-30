from django.urls import re_path
from apps.explainability.views import (
    XAIExplanationListView, XAIExplanationDetailView,
    XAIDecisionListView, XAIDecisionDetailView
)

urlpatterns = [
    re_path(r"^xai/explanations/?$", XAIExplanationListView.as_view(), name="xai-explanations-list"),
    re_path(r"^xai/explanations/(?P<pk>[0-9a-f-]+)/?$", XAIExplanationDetailView.as_view(), name="xai-explanation-detail"),
    re_path(r"^xai/decisions/?$", XAIDecisionListView.as_view(), name="xai-decisions-list-xai"),
    re_path(r"^xai/decisions/(?P<pk>[0-9a-f-]+)/?$", XAIDecisionDetailView.as_view(), name="xai-decision-detail-xai"),

    re_path(r"^explanations/?$", XAIExplanationListView.as_view(), name="explanations-list"),
    re_path(r"^explanations/(?P<pk>[0-9a-f-]+)/?$", XAIExplanationDetailView.as_view(), name="explanation-detail"),
    re_path(r"^decisions/?$", XAIDecisionListView.as_view(), name="decisions-list"),
    re_path(r"^decisions/(?P<pk>[0-9a-f-]+)/?$", XAIDecisionDetailView.as_view(), name="decision-detail"),
    re_path(r"^decisions/(?P<pk>[0-9a-f-]+)/explanation/?$", XAIDecisionDetailView.as_view(), name="decision-explanation"),
    re_path(r"^$", XAIDecisionListView.as_view(), name="decisions-root"),
]
