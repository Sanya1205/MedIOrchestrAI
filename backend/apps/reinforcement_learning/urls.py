from django.urls import path, re_path
from apps.reinforcement_learning.views import RLPolicyView, RLTrainView, RLRecommendView, RLTransitionsView

urlpatterns = [
    re_path(r"^policy/?$", RLPolicyView.as_view(), name="rl-policy"),
    re_path(r"^train/?$", RLTrainView.as_view(), name="rl-train"),
    re_path(r"^recommend/?$", RLRecommendView.as_view(), name="rl-recommend"),
    re_path(r"^transitions/?$", RLTransitionsView.as_view(), name="rl-transitions"),
]
