"""
Edge Gateway MQTT Ingestion Bridge
Allows physical ESP32 microcontrollers or industrial PLCs publishing over MQTT
to stream telemetry directly into the Edge-Cloud anomaly detection pipeline.
Supports standard MQTT broker topics: 'industrial/telemetry/#' or 'esp32/telemetry'.
"""

import json
import time
import threading
from typing import Optional, Callable, Dict, Any

class EdgeMQTTBridge:
    def __init__(
        self,
        broker_host: str = "localhost",
        broker_port: int = 1883,
        topic: str = "industrial/telemetry/#",
        on_message_callback: Optional[Callable[[Dict[str, Any]], None]] = None
    ):
        self.broker_host = broker_host
        self.broker_port = broker_port
        self.topic = topic
        self.on_message_callback = on_message_callback
        self.is_connected = False
        self.client = None
        self.messages_received_count = 0

    def start(self):
        """Attempts to connect to external MQTT broker if paho-mqtt is available."""
        try:
            import paho.mqtt.client as mqtt # type: ignore
            
            self.client = mqtt.Client(client_id="vortex-edge-gateway-bridge")
            
            def on_connect(client, userdata, flags, rc):
                if rc == 0:
                    self.is_connected = True
                    print(f"[MQTT BRIDGE] Connected to broker {self.broker_host}:{self.broker_port}")
                    client.subscribe(self.topic)
                else:
                    print(f"[MQTT BRIDGE] Connection failed with code {rc}")

            def on_message(client, userdata, msg):
                try:
                    self.messages_received_count += 1
                    payload = json.loads(msg.payload.decode('utf-8'))
                    if self.on_message_callback:
                        self.on_message_callback(payload)
                except Exception as e:
                    print(f"[MQTT BRIDGE] Failed to parse message: {e}")

            self.client.on_connect = on_connect
            self.client.on_message = on_message
            
            # Start network loop in daemon thread
            t = threading.Thread(target=self._run_loop, daemon=True)
            t.start()
        except ImportError:
            print("[MQTT BRIDGE] paho-mqtt not installed; running in HTTP/WebSocket dual ingestion mode.")

    def _run_loop(self):
        try:
            self.client.connect(self.broker_host, self.broker_port, 60)
            self.client.loop_forever()
        except Exception as e:
            print(f"[MQTT BRIDGE] Broker offline ({self.broker_host}:{self.broker_port}). Ingestion via HTTP REST /api/telemetry and WebSockets remains active.")

    def ingest_mqtt_payload(self, raw_json_str: str) -> Dict[str, Any]:
        """Direct helper to parse and ingest MQTT JSON string."""
        data = json.loads(raw_json_str)
        self.messages_received_count += 1
        if self.on_message_callback:
            self.on_message_callback(data)
        return data

    def get_status(self) -> Dict[str, Any]:
        return {
            "broker_host": self.broker_host,
            "broker_port": self.broker_port,
            "topic": self.topic,
            "is_connected": self.is_connected,
            "messages_received": self.messages_received_count
        }

