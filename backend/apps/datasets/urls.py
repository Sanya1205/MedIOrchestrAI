from django.urls import path, re_path
from apps.datasets.views import (
    DatasetListCreateView, DatasetUploadView, DatasetDetailView,
    DatasetProfileView, DatasetMappingView, DatasetCapabilitiesView, DatasetPreviewView
)

urlpatterns = [
    re_path(r"^$", DatasetListCreateView.as_view(), name="dataset-list-create"),
    re_path(r"^upload/?$", DatasetUploadView.as_view(), name="dataset-upload"),
    re_path(r"^(?P<pk>[0-9a-f-]+)/?$", DatasetDetailView.as_view(), name="dataset-detail"),
    re_path(r"^(?P<pk>[0-9a-f-]+)/profile/?$", DatasetProfileView.as_view(), name="dataset-profile"),
    re_path(r"^(?P<pk>[0-9a-f-]+)/mapping/?$", DatasetMappingView.as_view(), name="dataset-mapping"),
    re_path(r"^(?P<pk>[0-9a-f-]+)/capabilities/?$", DatasetCapabilitiesView.as_view(), name="dataset-capabilities"),
    re_path(r"^(?P<pk>[0-9a-f-]+)/preview/?$", DatasetPreviewView.as_view(), name="dataset-preview"),
]
