from django.contrib import admin
from django.urls import path, include
from apps.authentication.views import UserProfileView, ProfileHospitalView, ProfilePatientsView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/", include("apps.authentication.urls")),
    path("api/profile", UserProfileView.as_view(), name="profile-root"),
    path("api/profile/hospital", ProfileHospitalView.as_view(), name="profile-hospital-root"),
    path("api/profile/patients", ProfilePatientsView.as_view(), name="profile-patients-root"),
    path("api/datasets/", include("apps.datasets.urls")),
    path("api/analytics/", include("apps.metrics.urls")),
    path("api/metrics/", include("apps.metrics.urls")),
    path("api/rl/", include("apps.reinforcement_learning.urls")),
    path("api/agents/", include("apps.agents.urls")),
    path("api/simulation/", include("apps.simulation.urls")),
    path("api/safety/", include("apps.safety.urls")),
    path("api/xai/", include("apps.explainability.urls")),
    path("api/explanations/", include("apps.explainability.urls")),
    path("api/decisions/", include("apps.explainability.urls")),
    path("api/", include("apps.hospital.urls")),
    path("api/", include("apps.experiments.urls")),
    path("api/", include("apps.agents.urls")),
    path("api/", include("apps.simulation.urls")),
    path("api/", include("apps.explainability.urls")),
]
