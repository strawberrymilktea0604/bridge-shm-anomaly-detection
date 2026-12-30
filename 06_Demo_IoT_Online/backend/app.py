# -*- coding: utf-8 -*-
"""
FastAPI Backend cho Demo IoT Online Giai doan 6 (`06_Demo_IoT_Online/`).

Chay mac dinh (che do local du phong 1 lenh, khong can Mosquitto):
    python -m uvicorn backend.app:app --host 0.0.0.0 --port 8000

Chay voi MQTT broker cuc bo (localhost:1883):
    set SHM_TRANSPORT=mqtt
    python -m uvicorn backend.app:app --host 0.0.0.0 --port 8000
"""
from __future__ import annotations

import asyncio
import json
import logging
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .bridge_engine import BridgeEngine, BridgeSessionState
from .bridge_streamer import (
    BridgeScenarioData,
    build_preroll_waveforms,
    build_tick_packet,
    load_bridge_scenario,
)
from .config import (
    ARTIFACT_DIR,
    ARTIFACT_SUBSET,
    BATCH_SAMPLES,
    BRIDGE_SCENARIOS,
    DEFAULT_BRIDGE_SCENARIO,
    DEFAULT_THRESHOLD_KEY,
    DEFAULT_TRANSPORT,
    DEFAULT_WTG3_FEATURE_SET,
    DEFAULT_WTG3_MODEL,
    DEFAULT_WTG3_SEGMENT,
    ENV_VERSIONS_PATH,
    F_BASE,
    FRONTEND_DIR,
    FS_HZ,
    MQTT_HOST,
    MQTT_PORT,
    MQTT_TOPIC_RAW,
    STRIDE_SAMPLES,
    WINDOW_SAMPLES,
    WTG3_SCORES_CSV,
    WTG3_SEGMENTS,
)
from .mqtt_client import MqttBridgeTransport
from .schemas import ControlRequest
from .wtg3_replayer import WTG3Replayer, WTG3SessionState

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("shm_gd6")


class WsHub:
    """Quan ly tap ket noi WebSocket va broadcast an toan."""

    def __init__(self) -> None:
        self._clients: set[WebSocket] = set()

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        self._clients.add(ws)

    def disconnect(self, ws: WebSocket) -> None:
        self._clients.discard(ws)

    async def broadcast(self, message: dict[str, Any]) -> None:
        dead: list[WebSocket] = []
        text = json.dumps(message, ensure_ascii=False)
        for ws in list(self._clients):
            try:
                await ws.send_text(text)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self._clients.discard(ws)

    @property
    def count(self) -> int:
        return len(self._clients)


class DemoController:
    """Bo dieu phoi duy nhat cho ca 2 nhanh (chi chay 1 stream tich cuc tai 1 thoi diem)."""

    def __init__(self) -> None:
        self.transport_requested = DEFAULT_TRANSPORT.lower()
        self.transport_active = "local"
        self.mqtt = MqttBridgeTransport(MQTT_HOST, MQTT_PORT, MQTT_TOPIC_RAW)
        self.env_check: dict[str, Any] = {}

        self.bridge_engine = BridgeEngine()
        self.wtg3_replayer = WTG3Replayer()
        self._scenario_cache: dict[str, BridgeScenarioData] = {}

        self.ws_bridge = WsHub()
        self.ws_wtg3 = WsHub()

        # Trang thai Tab 1 (Bridge)
        self.bridge_scenario_id = DEFAULT_BRIDGE_SCENARIO
        self.bridge_speed = 1.0
        self.bridge_pre_roll = True
        self.bridge_running = False
        self.bridge_cursor = 0
        self.bridge_state: BridgeSessionState = self.bridge_engine.create_state(
            self.bridge_scenario_id,
            BRIDGE_SCENARIOS[self.bridge_scenario_id]["cut_time_s"],
        )
        self.bridge_task: asyncio.Task | None = None
        self.bridge_last_inference: dict[str, Any] | None = None
        self.bridge_ended = False

        # Trang thai Tab 2 (WTG3)
        self.wtg3_segment_id = DEFAULT_WTG3_SEGMENT
        self.wtg3_feature_set = DEFAULT_WTG3_FEATURE_SET
        self.wtg3_model = DEFAULT_WTG3_MODEL
        self.wtg3_rate_hz = 20.0
        self.wtg3_running = False
        self.wtg3_seg_df = self.wtg3_replayer.get_segment_df(self.wtg3_segment_id)
        self.wtg3_state: WTG3SessionState = self.wtg3_replayer.create_state(
            self.wtg3_segment_id, self.wtg3_feature_set, self.wtg3_model
        )
        self.wtg3_task: asyncio.Task | None = None
        self.wtg3_ended = False

    def _check_env_versions(self) -> dict[str, Any]:
        import numpy as np
        import sklearn

        cur = {"numpy": np.__version__, "sklearn": sklearn.__version__}
        expected: dict[str, Any] = {}
        if ENV_VERSIONS_PATH.exists():
            with open(ENV_VERSIONS_PATH, "r", encoding="utf-8") as fh:
                raw = json.load(fh)
            expected = {"numpy": raw.get("numpy"), "sklearn": raw.get("sklearn")}
            if expected.get("sklearn") != cur["sklearn"]:
                logger.warning(
                    "Lech phien ban scikit-learn: artifact=%s, local=%s",
                    expected.get("sklearn"), cur["sklearn"],
                )
            if expected.get("numpy") != cur["numpy"]:
                logger.info(
                    "Luu y phien ban numpy: artifact=%s, local=%s (da kiem thu tuong thich o GD5)",
                    expected.get("numpy"), cur["numpy"],
                )
        return {"current": cur, "artifact_env": expected}

    def get_scenario(self, scenario_id: str) -> BridgeScenarioData:
        if scenario_id not in self._scenario_cache:
            logger.info("Dang nap kich ban %s va tai dung xe/gio tu seed...", scenario_id)
            self._scenario_cache[scenario_id] = load_bridge_scenario(scenario_id)
        return self._scenario_cache[scenario_id]

    async def startup(self) -> None:
        self.env_check = self._check_env_versions()
        if not (ARTIFACT_DIR / "thresholds.json").exists():
            raise RuntimeError(f"Thieu artifact thresholds.json tai {ARTIFACT_DIR}")
        if not WTG3_SCORES_CSV.exists():
            raise RuntimeError(f"Thieu du lieu WTG3 tai {WTG3_SCORES_CSV}")

        # Nap san kich ban mac dinh de bam Start phan hoi tuc thi
        self.get_scenario(self.bridge_scenario_id)

        if self.transport_requested == "mqtt":
            loop = asyncio.get_running_loop()
            ok = self.mqtt.connect(lambda _msg: None, loop=loop, timeout_s=2.0)
            self.transport_active = "mqtt" if ok else "local"
        else:
            self.transport_active = "local"

        logger.info("SHM Gateway GD6 san sang (transport=%s, artifact=%s)", self.transport_active, ARTIFACT_SUBSET)

    async def shutdown(self) -> None:
        await self._cancel_bridge_task()
        await self._cancel_wtg3_task()
        self.mqtt.close()

    async def _cancel_bridge_task(self) -> None:
        self.bridge_running = False
        if self.bridge_task is not None and not self.bridge_task.done():
            self.bridge_task.cancel()
            try:
                await self.bridge_task
            except asyncio.CancelledError:
                pass
        self.bridge_task = None

    async def _cancel_wtg3_task(self) -> None:
        self.wtg3_running = False
        if self.wtg3_task is not None and not self.wtg3_task.done():
            self.wtg3_task.cancel()
            try:
                await self.wtg3_task
            except asyncio.CancelledError:
                pass
        self.wtg3_task = None

    async def _broadcast_bridge_status(self) -> None:
        scen = self.get_scenario(self.bridge_scenario_id)
        await self.ws_bridge.broadcast({
            "type": "status",
            "running": self.bridge_running,
            "ended": self.bridge_ended,
            "scenario": scen.info_dict(),
            "speed": self.bridge_speed,
            "pre_roll": self.bridge_pre_roll,
            "cursor": self.bridge_cursor,
            "transport": self.transport_active,
        })

    async def _broadcast_wtg3_status(self) -> None:
        await self.ws_wtg3.broadcast({
            "type": "status",
            "running": self.wtg3_running,
            "ended": self.wtg3_ended,
            "segment": self.wtg3_segment_id,
            "feature_set": self.wtg3_feature_set,
            "model": self.wtg3_model,
            "rate_hz": self.wtg3_rate_hz,
            "idx": self.wtg3_state.idx,
            "total": int(len(self.wtg3_seg_df)),
        })

    async def reset_bridge(self, scenario_id: str | None = None) -> None:
        await self._cancel_bridge_task()
        if scenario_id is not None:
            if scenario_id not in BRIDGE_SCENARIOS:
                raise HTTPException(status_code=400, detail=f"Kich ban khong hop le: {scenario_id}")
            self.bridge_scenario_id = scenario_id
        self.get_scenario(self.bridge_scenario_id)
        self.bridge_cursor = 0
        self.bridge_ended = False
        self.bridge_last_inference = None
        self.bridge_state = self.bridge_engine.create_state(
            self.bridge_scenario_id,
            BRIDGE_SCENARIOS[self.bridge_scenario_id]["cut_time_s"],
        )
        await self.ws_bridge.broadcast({"type": "reset", "scenario": self.get_scenario(self.bridge_scenario_id).info_dict()})
        await self._broadcast_bridge_status()

    async def reset_wtg3(
        self,
        segment_id: str | None = None,
        feature_set: str | None = None,
        model: str | None = None,
    ) -> None:
        await self._cancel_wtg3_task()
        if segment_id is not None:
            if segment_id not in WTG3_SEGMENTS:
                raise HTTPException(status_code=400, detail=f"Segment khong hop le: {segment_id}")
            self.wtg3_segment_id = segment_id
        if feature_set is not None:
            if feature_set not in ("dyn17", "tilt18"):
                raise HTTPException(status_code=400, detail=f"feature_set khong hop le: {feature_set}")
            self.wtg3_feature_set = feature_set
        if model is not None:
            if model not in ("pca_t2", "pca_q", "pca_phi", "mahalanobis", "isoforest", "ocsvm", "autoencoder"):
                raise HTTPException(status_code=400, detail=f"model khong hop le: {model}")
            self.wtg3_model = model

        self.wtg3_seg_df = self.wtg3_replayer.get_segment_df(self.wtg3_segment_id)
        self.wtg3_state = self.wtg3_replayer.create_state(
            self.wtg3_segment_id, self.wtg3_feature_set, self.wtg3_model
        )
        self.wtg3_ended = False
        await self.ws_wtg3.broadcast({"type": "reset", "segment": self.wtg3_segment_id})
        await self._broadcast_wtg3_status()

    async def _run_bridge_loop(self) -> None:
        try:
            scen = self.get_scenario(self.bridge_scenario_id)
            self.bridge_running = True
            await self._broadcast_bridge_status()

            # Pre-roll 30 s dau de co ngay diem bat thuong tai t=30.0 s
            if self.bridge_cursor == 0 and self.bridge_pre_roll and scen.n_samples >= WINDOW_SAMPLES:
                pre_batch = scen.data[:WINDOW_SAMPLES]
                self.bridge_state.buffer.push_batch(pre_batch)
                self.bridge_cursor = WINDOW_SAMPLES
                t_end = WINDOW_SAMPLES / FS_HZ

                pre_waves = build_preroll_waveforms(scen, WINDOW_SAMPLES)
                await self.ws_bridge.broadcast({
                    "type": "preroll",
                    "scenario": scen.scenario_id,
                    "waveforms": pre_waves,
                })
                inf = self.bridge_engine.infer_window(
                    self.bridge_state.buffer.get_window(), t_end, self.bridge_state, update_alarm=True
                )
                self.bridge_last_inference = inf
                await self.ws_bridge.broadcast(inf)
                self.bridge_state.samples_since_infer = 0

            while self.bridge_running and self.bridge_cursor < scen.n_samples:
                t_loop_start = asyncio.get_running_loop().time()
                next_cursor = min(scen.n_samples, self.bridge_cursor + BATCH_SAMPLES)
                chunk = scen.data[self.bridge_cursor:next_cursor]
                self.bridge_state.buffer.push_batch(chunk)
                self.bridge_state.samples_since_infer += len(chunk)

                tick = build_tick_packet(scen, self.bridge_cursor, next_cursor)
                if self.transport_active == "mqtt":
                    self.mqtt.publish({"scenario": scen.scenario_id, "t_s": tick["t_s"], "waveforms": tick["waveforms"]})
                await self.ws_bridge.broadcast(tick)

                self.bridge_cursor = next_cursor

                if self.bridge_state.buffer.is_full and self.bridge_state.samples_since_infer >= STRIDE_SAMPLES:
                    t_end = self.bridge_cursor / FS_HZ
                    inf = self.bridge_engine.infer_window(
                        self.bridge_state.buffer.get_window(), t_end, self.bridge_state, update_alarm=True
                    )
                    self.bridge_last_inference = inf
                    await self.ws_bridge.broadcast(inf)
                    self.bridge_state.samples_since_infer = 0

                dt_target = (BATCH_SAMPLES / FS_HZ) / max(self.bridge_speed, 0.25)
                elapsed = asyncio.get_running_loop().time() - t_loop_start
                await asyncio.sleep(max(0.005, dt_target - elapsed))

            if self.bridge_cursor >= scen.n_samples:
                self.bridge_ended = True
                self.bridge_running = False
                await self.ws_bridge.broadcast({"type": "ended", "scenario": scen.scenario_id})
                await self._broadcast_bridge_status()
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            logger.exception("Loi trong bridge stream loop: %s", exc)
            self.bridge_running = False
            await self._broadcast_bridge_status()

    async def _run_wtg3_loop(self) -> None:
        try:
            self.wtg3_running = True
            await self._broadcast_wtg3_status()

            while self.wtg3_running:
                t_loop_start = asyncio.get_running_loop().time()
                pkt = self.wtg3_replayer.step(self.wtg3_seg_df, self.wtg3_state)
                if pkt is None:
                    self.wtg3_ended = True
                    self.wtg3_running = False
                    await self.ws_wtg3.broadcast({"type": "ended", "segment": self.wtg3_segment_id})
                    await self._broadcast_wtg3_status()
                    break
                await self.ws_wtg3.broadcast(pkt)
                dt_target = 1.0 / max(self.wtg3_rate_hz, 1.0)
                elapsed = asyncio.get_running_loop().time() - t_loop_start
                await asyncio.sleep(max(0.005, dt_target - elapsed))
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            logger.exception("Loi trong WTG3 replay loop: %s", exc)
            self.wtg3_running = False
            await self._broadcast_wtg3_status()

    async def handle_control(self, req: ControlRequest) -> dict[str, Any]:
        if req.tab == "bridge":
            if req.speed is not None:
                self.bridge_speed = float(req.speed)
            if req.pre_roll is not None:
                self.bridge_pre_roll = bool(req.pre_roll)

            if req.action == "configure":
                if req.scenario and req.scenario != self.bridge_scenario_id:
                    await self.reset_bridge(req.scenario)
                else:
                    await self._broadcast_bridge_status()
            elif req.action == "reset":
                await self.reset_bridge(req.scenario)
            elif req.action == "pause":
                await self._cancel_bridge_task()
                await self._broadcast_bridge_status()
            elif req.action == "start":
                # Quy tac 1 stream tich cuc: tu dong pause tab WTG3
                if self.wtg3_running:
                    await self._cancel_wtg3_task()
                    await self._broadcast_wtg3_status()
                if req.scenario and req.scenario != self.bridge_scenario_id:
                    await self.reset_bridge(req.scenario)
                elif self.bridge_ended:
                    await self.reset_bridge(self.bridge_scenario_id)
                if not self.bridge_running:
                    self.bridge_task = asyncio.create_task(self._run_bridge_loop())

            return {"ok": True, "tab": "bridge", "running": self.bridge_running, "scenario": self.bridge_scenario_id}

        # Tab 2: WTG3
        if req.rate_hz is not None:
            self.wtg3_rate_hz = float(req.rate_hz)

        if req.action == "configure":
            changed = (
                (req.segment is not None and req.segment != self.wtg3_segment_id)
                or (req.feature_set is not None and req.feature_set != self.wtg3_feature_set)
                or (req.model is not None and req.model != self.wtg3_model)
            )
            if changed:
                await self.reset_wtg3(req.segment, req.feature_set, req.model)
            else:
                await self._broadcast_wtg3_status()
        elif req.action == "reset":
            await self.reset_wtg3(req.segment, req.feature_set, req.model)
        elif req.action == "pause":
            await self._cancel_wtg3_task()
            await self._broadcast_wtg3_status()
        elif req.action == "start":
            # Quy tac 1 stream tich cuc: tu dong pause tab Bridge
            if self.bridge_running:
                await self._cancel_bridge_task()
                await self._broadcast_bridge_status()
            changed = (
                (req.segment is not None and req.segment != self.wtg3_segment_id)
                or (req.feature_set is not None and req.feature_set != self.wtg3_feature_set)
                or (req.model is not None and req.model != self.wtg3_model)
            )
            if changed:
                await self.reset_wtg3(req.segment, req.feature_set, req.model)
            elif self.wtg3_ended:
                await self.reset_wtg3()
            if not self.wtg3_running:
                self.wtg3_task = asyncio.create_task(self._run_wtg3_loop())

        return {"ok": True, "tab": "wtg3", "running": self.wtg3_running, "segment": self.wtg3_segment_id}

    def health_dict(self) -> dict[str, Any]:
        return {
            "status": "ok",
            "transport_requested": self.transport_requested,
            "transport_active": self.transport_active,
            "artifact": {
                "subset": ARTIFACT_SUBSET,
                "threshold_key": DEFAULT_THRESHOLD_KEY,
                "path": str(ARTIFACT_DIR),
                "ready": (ARTIFACT_DIR / "thresholds.json").exists(),
            },
            "wtg3_ready": WTG3_SCORES_CSV.exists(),
            "f_base": F_BASE,
            "scenarios": [self.get_scenario(k).info_dict() for k in BRIDGE_SCENARIOS],
            "wtg3_segments": list(WTG3_SEGMENTS.values()),
            "env": self.env_check,
            "clients": {"bridge": self.ws_bridge.count, "wtg3": self.ws_wtg3.count},
        }


controller = DemoController()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await controller.startup()
    yield
    await controller.shutdown()


app = FastAPI(title="SHM Bridge 540 m & WTG3 Demo IoT Online", lifespan=lifespan)

if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


@app.get("/")
async def index():
    index_path = FRONTEND_DIR / "index.html"
    if not index_path.exists():
        raise HTTPException(status_code=404, detail="Khong tim thay frontend/index.html")
    return FileResponse(str(index_path))


@app.get("/api/health")
async def api_health():
    return controller.health_dict()


@app.post("/api/control")
async def api_control(req: ControlRequest):
    return await controller.handle_control(req)


@app.websocket("/ws/bridge")
async def ws_bridge_endpoint(ws: WebSocket):
    await controller.ws_bridge.connect(ws)
    try:
        scen = controller.get_scenario(controller.bridge_scenario_id)
        await ws.send_text(json.dumps({
            "type": "status",
            "running": controller.bridge_running,
            "ended": controller.bridge_ended,
            "scenario": scen.info_dict(),
            "speed": controller.bridge_speed,
            "pre_roll": controller.bridge_pre_roll,
            "cursor": controller.bridge_cursor,
            "transport": controller.transport_active,
        }, ensure_ascii=False))
        if controller.bridge_last_inference is not None:
            await ws.send_text(json.dumps(controller.bridge_last_inference, ensure_ascii=False))
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        controller.ws_bridge.disconnect(ws)
    except Exception:
        controller.ws_bridge.disconnect(ws)


@app.websocket("/ws/wtg3")
async def ws_wtg3_endpoint(ws: WebSocket):
    await controller.ws_wtg3.connect(ws)
    try:
        await ws.send_text(json.dumps({
            "type": "status",
            "running": controller.wtg3_running,
            "ended": controller.wtg3_ended,
            "segment": controller.wtg3_segment_id,
            "feature_set": controller.wtg3_feature_set,
            "model": controller.wtg3_model,
            "rate_hz": controller.wtg3_rate_hz,
            "idx": controller.wtg3_state.idx,
            "total": int(len(controller.wtg3_seg_df)),
        }, ensure_ascii=False))
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        controller.ws_wtg3.disconnect(ws)
    except Exception:
        controller.ws_wtg3.disconnect(ws)
