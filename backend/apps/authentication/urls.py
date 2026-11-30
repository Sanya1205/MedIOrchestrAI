from django.urls import path
from apps.authentication.views import (
    RegisterHospitalView, JoinHospitalView, LoginView, RefreshTokenView,
    LogoutView, MeView, ForgotPasswordView, ResetPasswordView,
    UserProfileView, ProfileHospitalView, ProfilePatientsView
)

urlpatterns = [
    path("register-hospital", RegisterHospitalView.as_view(), name="auth-register-hospital"),
    path("join-hospital", JoinHospitalView.as_view(), name="auth-join-hospital"),
    path("login", LoginView.as_view(), name="auth-login"),
    path("refresh", RefreshTokenView.as_view(), name="auth-refresh"),
    path("logout", LogoutView.as_view(), name="auth-logout"),
    path("me", MeView.as_view(), name="auth-me"),
    path("forgot-password", ForgotPasswordView.as_view(), name="auth-forgot-password"),
    path("reset-password", ResetPasswordView.as_view(), name="auth-reset-password"),
    path("profile", UserProfileView.as_view(), name="user-profile"),
    path("profile/hospital", ProfileHospitalView.as_view(), name="profile-hospital"),
    path("profile/patients", ProfilePatientsView.as_view(), name="profile-patients"),
]
