from django.urls import re_path
from apps.safety.views import (
    SafetyRuleListCreateView, SafetyRuleDetailView, SafetyDecisionListView,
    SafetyEventsView, SafetyAlertsListView, SafetyAlertAcknowledgeView, TrustScoreView
)

urlpatterns = [
    re_path(r"^rules/?$", SafetyRuleListCreateView.as_view(), name="safety-rule-list"),
    re_path(r"^rules/(?P<pk>[0-9a-f-]+)/?$", SafetyRuleDetailView.as_view(), name="safety-rule-detail"),
    re_path(r"^decisions/?$", SafetyDecisionListView.as_view(), name="safety-decision-list"),
    re_path(r"^events/?$", SafetyEventsView.as_view(), name="safety-events"),
    re_path(r"^alerts/?$", SafetyAlertsListView.as_view(), name="safety-alerts-list"),
    re_path(r"^alerts/(?P<pk>[0-9a-f-]+)/acknowledge/?$", SafetyAlertAcknowledgeView.as_view(), name="safety-alert-ack"),
    re_path(r"^trust-score/?$", TrustScoreView.as_view(), name="safety-trust-score"),
]
