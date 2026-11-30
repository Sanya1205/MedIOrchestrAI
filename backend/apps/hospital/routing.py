from django.urls import re_path
from apps.hospital.consumers import HospitalConsumer

websocket_urlpatterns = [
    re_path(r"^ws/hospital/?$", HospitalConsumer.as_asgi()),
    re_path(r"^ws/events/?$", HospitalConsumer.as_asgi()),
]
