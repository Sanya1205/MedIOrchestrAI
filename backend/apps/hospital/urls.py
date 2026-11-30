from django.urls import re_path
from apps.hospital.views import (
    PatientListCreateView, PatientDetailView, TriageExecutionView,
    DoctorListCreateView, DoctorDetailView, DoctorAssignView,
    NurseListCreateView, NurseDetailView,
    StaffScheduleListCreateView,
    BedListCreateView, BedDetailView, BedAssignView, BedReleaseView,
    ResourceListCreateView, ResourceDetailView, ResourceReserveView,
    PharmacyInventoryListCreateView, HospitalOverviewView
)

urlpatterns = [
    # Patients & Triage
    re_path(r"^patients/?$", PatientListCreateView.as_view(), name="patient-list"),
    re_path(r"^patients/(?P<pk>[0-9a-f-]+)/?$", PatientDetailView.as_view(), name="patient-detail"),
    re_path(r"^triage/?$", TriageExecutionView.as_view(), name="triage-execute"),
    re_path(r"^triage/(?P<patient_id>[0-9a-f-]+)/?$", TriageExecutionView.as_view(), name="triage-detail"),

    # Beds
    re_path(r"^beds/?$", BedListCreateView.as_view(), name="bed-list"),
    re_path(r"^beds/(?P<pk>[0-9a-f-]+)/?$", BedDetailView.as_view(), name="bed-detail"),
    re_path(r"^beds/(?P<pk>[0-9a-f-]+)/assign/?$", BedAssignView.as_view(), name="bed-assign"),
    re_path(r"^beds/(?P<pk>[0-9a-f-]+)/release/?$", BedReleaseView.as_view(), name="bed-release"),

    # Doctors & Staff
    re_path(r"^doctors/?$", DoctorListCreateView.as_view(), name="doctor-list"),
    re_path(r"^doctors/(?P<pk>[0-9a-f-]+)/?$", DoctorDetailView.as_view(), name="doctor-detail"),
    re_path(r"^doctors/(?P<pk>[0-9a-f-]+)/assign/?$", DoctorAssignView.as_view(), name="doctor-assign"),
    re_path(r"^nurses/?$", NurseListCreateView.as_view(), name="nurse-list"),
    re_path(r"^nurses/(?P<pk>[0-9a-f-]+)/?$", NurseDetailView.as_view(), name="nurse-detail"),
    re_path(r"^staff-schedules/?$", StaffScheduleListCreateView.as_view(), name="staff-schedule-list"),

    # Resources
    re_path(r"^resources/?$", ResourceListCreateView.as_view(), name="resource-list"),
    re_path(r"^resources/(?P<pk>[0-9a-f-]+)/?$", ResourceDetailView.as_view(), name="resource-detail"),
    re_path(r"^resources/(?P<pk>[0-9a-f-]+)/reserve/?$", ResourceReserveView.as_view(), name="resource-reserve"),
    re_path(r"^pharmacy/?$", PharmacyInventoryListCreateView.as_view(), name="pharmacy-list"),

    # Live Hospital Overview
    re_path(r"^hospital/overview/?$", HospitalOverviewView.as_view(), name="hospital-overview"),
    re_path(r"^overview/?$", HospitalOverviewView.as_view(), name="hospital-overview-alias"),
]
