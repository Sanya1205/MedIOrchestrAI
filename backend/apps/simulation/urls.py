from django.urls import re_path
from apps.simulation.views import (
    SimulationStatusView, SimulationStartView, SimulationPauseView,
    SimulationResetView, SimulationTickView
)

urlpatterns = [
    re_path(r"^simulation/status/?$", SimulationStatusView.as_view(), name="simulation-status"),
    re_path(r"^simulation/start/?$", SimulationStartView.as_view(), name="simulation-start"),
    re_path(r"^simulation/pause/?$", SimulationPauseView.as_view(), name="simulation-pause"),
    re_path(r"^simulation/reset/?$", SimulationResetView.as_view(), name="simulation-reset"),
    re_path(r"^simulation/tick/?$", SimulationTickView.as_view(), name="simulation-tick"),
]
