import json
import datetime
from django.core.serializers.json import DjangoJSONEncoder
from channels.generic.websocket import AsyncJsonWebsocketConsumer


class HospitalConsumer(AsyncJsonWebsocketConsumer):
    @classmethod
    async def encode_json(cls, content):
        return json.dumps(content, cls=DjangoJSONEncoder)

    async def connect(self):
        user = self.scope.get("user")
        hospital_id = self.scope.get("hospital_id")

        if not user or not getattr(user, "is_authenticated", False) or not hospital_id:
            # Reject unauthenticated connections
            await self.close(code=4001)
            return

        self.hospital_id = str(hospital_id).replace("-", "_")
        self.hospital_group_name = f"hospital_{self.hospital_id}"

        # Join the hospital channel group
        await self.channel_layer.group_add(
            self.hospital_group_name,
            self.channel_name,
        )

        await self.accept()

        # Send initial connected status event
        await self.send_json({
            "type": "SYSTEM_STATUS_CHANGED",
            "event_type": "SYSTEM_STATUS_CHANGED",
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "payload": {
                "status": "LIVE",
                "hospital_id": str(hospital_id),
                "user_email": getattr(user, "email", ""),
                "role": self.scope.get("role", "VIEWER"),
                "message": "Connected to real-time hospital event stream",
            },
        })

    async def disconnect(self, close_code):
        if hasattr(self, "hospital_group_name"):
            await self.channel_layer.group_discard(
                self.hospital_group_name,
                self.channel_name,
            )

    async def receive_json(self, content):
        msg_type = content.get("type", "").upper()

        if msg_type == "PING":
            await self.send_json({
                "type": "PONG",
                "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                "payload": {},
            })

    async def hospital_event(self, event):
        """
        Handler for messages broadcasted to the hospital channel group.
        """
        event_data = event.get("event", {})
        await self.send_json(event_data)
