import datetime
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync


def broadcast_hospital_event(hospital_id, event_type: str, payload: dict):
    """
    Broadcast a standardized real-time event to all clients connected
    to the hospital's WebSocket channel group.

    Event schema:
    {
        "type": "BED_ASSIGNED",
        "timestamp": "2026-08-29T12:00:00.000Z",
        "payload": { ... }
    }
    """
    if not hospital_id:
        return

    channel_layer = get_channel_layer()
    if not channel_layer:
        return

    group_name = f"hospital_{str(hospital_id).replace('-', '_')}"
    timestamp = datetime.datetime.now(datetime.timezone.utc).isoformat()

    event_data = {
        "type": event_type,
        "event_type": event_type,
        "timestamp": timestamp,
        "payload": payload or {},
    }

    try:
        async_to_sync(channel_layer.group_send)(
            group_name,
            {
                "type": "hospital_event",
                "event": event_data,
            },
        )
    except Exception as e:
        # Avoid crashing synchronous caller if channel layer is temporarily unavailable
        print(f"[WebSocket Broadcast Error] {event_type} to {group_name}: {e}")
