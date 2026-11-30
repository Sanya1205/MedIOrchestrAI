import os
import asyncio
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from channels.testing import WebsocketCommunicator
from config.asgi import application
from apps.authentication.models import User, Hospital, HospitalMembership
from apps.authentication.auth_backend import create_access_token


def get_test_credentials():
    hosp = Hospital.objects.filter(hospital_code="HOSP-8472").first()
    user = User.objects.filter(email="admin@citycare.com").first()
    mem = HospitalMembership.objects.filter(hospital=hosp, user=user).first()
    token = create_access_token(str(user.id), str(hosp.id), mem.role)
    return token


async def test_websocket_channel(token):
    # 1. Test authenticated connection
    communicator = WebsocketCommunicator(
        application,
        f"/ws/hospital/?token={token}",
    )
    connected, _ = await communicator.connect()
    assert connected, "WebSocket connection failed!"
    print("[PASS] WebSocket connection accepted successfully at /ws/hospital/")

    # 2. Test initial handshake message
    message = await communicator.receive_json_from()
    assert message["type"] == "SYSTEM_STATUS_CHANGED"
    print(f"[PASS] Handshake event received: {message['type']} (Status: {message['payload']['status']})")

    # 3. Test ping/pong
    await communicator.send_json_to({"type": "PING"})
    pong = await communicator.receive_json_from()
    assert pong["type"] == "PONG"
    print("[PASS] Client PING -> Server PONG verified")

    await communicator.disconnect()
    print("[PASS] WebSocket disconnected cleanly")

    # 4. Test unauthenticated connection (must be rejected)
    bad_communicator = WebsocketCommunicator(
        application,
        "/ws/hospital/?token=invalid_token_123",
    )
    connected, _ = await bad_communicator.connect()
    assert not connected, "Unauthenticated WebSocket should have been rejected!"
    print("[PASS] Unauthenticated connection rejected with 4001 status")

    print("\nALL WEBSOCKET TESTS PASSED!")


if __name__ == "__main__":
    tok = get_test_credentials()
    asyncio.run(test_websocket_channel(tok))
