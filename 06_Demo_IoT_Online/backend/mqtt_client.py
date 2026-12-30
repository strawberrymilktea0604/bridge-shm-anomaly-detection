# -*- coding: utf-8 -*-
"""
Wrapper MQTT (paho-mqtt) cho che do `--transport mqtt`.
Chi kich hoat khi nguoi dung chon giao thuc MQTT voi Mosquitto cuc bo (localhost:1883).
"""
from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

from .config import MQTT_HOST, MQTT_PORT, MQTT_TOPIC_RAW

logger = logging.getLogger(__name__)


class MqttBridgeTransport:
    def __init__(
        self,
        host: str = MQTT_HOST,
        port: int = MQTT_PORT,
        topic: str = MQTT_TOPIC_RAW,
    ) -> None:
        self.host = host
        self.port = port
        self.topic = topic
        self._client = None
        self._connected = False

    @property
    def is_connected(self) -> bool:
        return self._connected

    def connect(self, on_message_cb, loop: asyncio.AbstractEventLoop, timeout_s: float = 2.0) -> bool:
        try:
            import paho.mqtt.client as mqtt  # type: ignore
        except ImportError:
            logger.warning("Chua cai `paho-mqtt`. Chuyen ve che do `local`.")
            return False

        try:
            client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="shm_gateway_gd6")
        except AttributeError:
            client = mqtt.Client(client_id="shm_gateway_gd6")

        def _on_connect(_client, _userdata, _flags, reason_code, _properties=None):
            if int(reason_code) == 0:
                self._connected = True
                _client.subscribe(self.topic)
                logger.info("MQTT connected %s:%d, subscribed %s", self.host, self.port, self.topic)

        def _on_message(_client, _userdata, msg):
            try:
                payload = json.loads(msg.payload.decode("utf-8"))
                loop.call_soon_threadsafe(on_message_cb, payload)
            except Exception as exc:
                logger.warning("MQTT payload loi: %s", exc)

        client.on_connect = _on_connect
        client.on_message = _on_message
        try:
            client.connect(self.host, self.port, keepalive=30)
            client.loop_start()
            import time
            deadline = time.monotonic() + timeout_s
            while not self._connected and time.monotonic() < deadline:
                time.sleep(0.05)
            if not self._connected:
                client.loop_stop()
                logger.warning("MQTT timeout sau %.1fs tai %s:%d.", timeout_s, self.host, self.port)
                return False
            self._client = client
            return True
        except Exception as exc:
            logger.warning("Khong ket noi duoc MQTT broker %s:%d: %s", self.host, self.port, exc)
            return False

    def publish(self, payload: dict[str, Any]) -> None:
        if self._client is not None and self._connected:
            self._client.publish(self.topic, json.dumps(payload), qos=0)

    def close(self) -> None:
        if self._client is not None:
            try:
                self._client.loop_stop()
                self._client.disconnect()
            except Exception:
                pass
            self._client = None
        self._connected = False
