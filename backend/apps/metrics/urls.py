from django.urls import re_path
from apps.metrics.views import DashboardAnalyticsView, MetricsListView

urlpatterns = [
    re_path(r"^dashboard/?$", DashboardAnalyticsView.as_view(), name="analytics-dashboard"),
    re_path(r"^metrics/?$", MetricsListView.as_view(), name="metrics-list"),
    re_path(r"^metrics/(?P<experiment_id>[0-9a-f-]+)/?$", MetricsListView.as_view(), name="metrics-detail"),
    re_path(r"^$", MetricsListView.as_view(), name="metrics-root"),
]
