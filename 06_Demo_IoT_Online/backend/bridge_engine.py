# -*- coding: utf-8 -*-
"""
Loi xu ly tin hieu & suy luan AI thoi gian thuc cho Nhanh 1 (Cau day vang 540 m).

Tai su dung truc tiep:
- `extract_window_features`, `preprocess_window` tu `03_XuLyTinHieu_DacTrung/signal_features.py`
- `AnomalyInferenceEngine` tu `04_MoHinh_PhatHienBatThuong/inference.py`
- `StreamAlarmFilter` tu `04_MoHinh_PhatHienBatThuong/calibration.py`
"""
from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from .config import (
    ARTIFACT_DIR,
    DEFAULT_THRESHOLD_KEY,
    F_BASE,
    FS_HZ,
    INFERENCE_MODELS,
    PRIMARY_MODEL,
    SENSOR_NAMES,
    WINDOW_SAMPLES,
)

# Cac module GD3 & GD4 da duoc them vao sys.path trong backend.config
from calibration import StreamAlarmFilter
from inference import AnomalyInferenceEngine
from signal_features import CH_IDX, extract_window_features, preprocess_window


class RingBuffer:
    """Bo dem vong NumPy kich thuoc (3000, 10) ung voi cua so 30 s @ 100 Hz."""

    def __init__(self, max_samples: int = WINDOW_SAMPLES, n_channels: int = len(SENSOR_NAMES)) -> None:
        self.max_samples = int(max_samples)
        self.n_channels = int(n_channels)
        self._buf = np.zeros((self.max_samples, self.n_channels), dtype=np.float64)
        self._pos = 0
        self._count = 0

    def reset(self) -> None:
        self._buf.fill(0.0)
        self._pos = 0
        self._count = 0

    def push_batch(self, batch: np.ndarray) -> None:
        arr = np.asarray(batch, dtype=np.float64)
        if arr.ndim != 2 or arr.shape[1] != self.n_channels:
            raise ValueError(f"Expected (m, {self.n_channels}), got {arr.shape}")
        m = arr.shape[0]
        if m >= self.max_samples:
            self._buf[:] = arr[-self.max_samples:]
            self._pos = 0
            self._count = self.max_samples
            return
        end = self._pos + m
        if end <= self.max_samples:
            self._buf[self._pos:end] = arr
        else:
            first = self.max_samples - self._pos
            self._buf[self._pos:] = arr[:first]
            self._buf[:end - self.max_samples] = arr[first:]
        self._pos = end % self.max_samples
        self._count = min(self.max_samples, self._count + m)

    @property
    def is_full(self) -> bool:
        return self._count >= self.max_samples

    def get_window(self) -> np.ndarray:
        if self._count < self.max_samples:
            return self._buf[:self._count].copy()
        if self._pos == 0:
            return self._buf.copy()
        return np.vstack([self._buf[self._pos:], self._buf[:self._pos]])


def _compute_fft_preview(x_bp: np.ndarray, fs: float = FS_HZ, f_min: float = 0.10, f_max: float = 2.50) -> dict[str, Any]:
    """
    Tinh pho FFT rut gon (0.10 - 2.50 Hz) tu tin hieu da khu troi + loc Butterworth.
    Dung Hanning window & nfft=4096 de cho ~98 diem muot, nhe khi gui qua WebSocket.
    """
    n = x_bp.shape[0]
    nfft = 4096
    win = np.hanning(n)
    scale = 2.0 / max(np.sum(win), 1e-12)
    freqs = np.fft.rfftfreq(nfft, d=1.0 / fs)
    mask = (freqs >= f_min) & (freqs <= f_max)
    f_sub = np.round(freqs[mask], 4)

    def _mag(ch_name: str) -> list[float]:
        spec = np.fft.rfft(x_bp[:, CH_IDX[ch_name]] * win, n=nfft)
        amp = np.abs(spec[mask]) * scale
        return [round(float(v), 5) for v in amp]

    return {
        "freqs": f_sub.tolist(),
        "cab_4030": _mag("at_cab_4030"),
        "cab_4020": _mag("at_cab_4020"),
        "ay_main_mid": _mag("ay_main_mid"),
        "f_base": F_BASE,
    }


@dataclass
class BridgeSessionState:
    scenario_id: str
    cut_time_s: float | None = None
    buffer: RingBuffer = field(default_factory=RingBuffer)
    alarm_filter: StreamAlarmFilter = field(default_factory=lambda: StreamAlarmFilter(k=2, m=3))
    samples_since_infer: int = 0
    first_red_t_s: float | None = None
    first_yellow_t_s: float | None = None
    cut_logged: bool = False
    last_status: str = "GREEN"
    history_t: deque[float] = field(default_factory=lambda: deque(maxlen=120))


class BridgeEngine:
    """Dong goi Inference Engine & RingBuffer de dung chung cho FastAPI va Unit Test."""

    def __init__(self, artifact_dir: str | None = None, threshold_key: str = DEFAULT_THRESHOLD_KEY) -> None:
        self.artifact_dir = str(artifact_dir or ARTIFACT_DIR)
        self.threshold_key = threshold_key
        self.engine = AnomalyInferenceEngine(self.artifact_dir, default_threshold_key=threshold_key, device="cpu")
        # Warm-up 1 lan de khong bi giat frame dau tien
        self._warmed_up = False

    def create_state(self, scenario_id: str, cut_time_s: float | None = None) -> BridgeSessionState:
        return BridgeSessionState(scenario_id=scenario_id, cut_time_s=cut_time_s)

    def infer_window(
        self,
        win_10ch: np.ndarray,
        t_end_s: float,
        state: BridgeSessionState,
        update_alarm: bool = True,
    ) -> dict[str, Any]:
        """Chay 1 luot trich xuat 60 dac trung + suy luan 3 mo hinh + cap nhat bo loc k=2/3."""
        t0 = time.perf_counter()
        feats = extract_window_features(win_10ch, fs=FS_HZ)
        x_bp, _ = preprocess_window(win_10ch, fs=FS_HZ)
        fft_data = _compute_fft_preview(x_bp, fs=FS_HZ)

        scores: dict[str, dict[str, Any]] = {}
        for m in INFERENCE_MODELS:
            res = self.engine.score_window(feats, m, threshold_key=self.threshold_key)
            scores[m] = {
                "score": round(float(res["score"]), 5),
                "threshold": round(float(res["threshold"]), 5),
                "norm_score": round(float(res["norm_score"]), 4),
                "z_score": round(float(res["z_score"]), 2),
                "is_anomaly": bool(res["is_anomaly"]),
            }

        cpu_ms = (time.perf_counter() - t0) * 1000.0
        primary_raw = scores[PRIMARY_MODEL]["is_anomaly"]

        if update_alarm:
            triggered = state.alarm_filter.update(primary_raw)
        else:
            triggered = sum(state.alarm_filter._buf) >= state.alarm_filter.k

        km_hits = int(sum(state.alarm_filter._buf))
        if triggered:
            status = "RED"
            if state.first_red_t_s is None:
                state.first_red_t_s = t_end_s
        elif km_hits == 1:
            status = "YELLOW"
            if state.first_yellow_t_s is None:
                state.first_yellow_t_s = t_end_s
        else:
            status = "GREEN"

        latency_s: float | None = None
        if state.cut_time_s is not None and state.first_red_t_s is not None:
            latency_s = round(state.first_red_t_s - state.cut_time_s, 1)

        state.last_status = status
        state.history_t.append(t_end_s)

        # Chi so vat ly then chot de hien thi o so do cau & 4 o metric
        features_key = {
            "f_cab_4030": round(float(feats.get("f_cab_4030", 0.0)), 3),
            "f_cab_4020": round(float(feats.get("f_cab_4020", 0.0)), 3),
            "f_m1": round(float(feats.get("f_m1", 0.0)), 3),
            "f_m3": round(float(feats.get("f_m3", 0.0)), 3),
            "rms_mid": round(float(feats.get("ay_main_mid_rms", 0.0)), 4),
            "rms_cab_4030": round(float(feats.get("at_cab_4030_rms", 0.0)), 4),
            "rms_cab_4020": round(float(feats.get("at_cab_4020_rms", 0.0)), 4),
            "ratio_cab": round(
                float(feats.get("at_cab_4030_rms", 0.0)) / max(float(feats.get("at_cab_4020_rms", 0.0)), 1e-6),
                3,
            ),
            "ratio_mid_1q": round(
                float(feats.get("ay_main_mid_rms", 0.0)) / max(float(feats.get("ay_main_1q_rms", 0.0)), 1e-6),
                3,
            ),
        }

        return {
            "type": "inference",
            "t_s": round(float(t_end_s), 1),
            "scenario": state.scenario_id,
            "scores": scores,
            "features_key": features_key,
            "fft_spectrum": fft_data,
            "alarm": {
                "status": status,
                "raw_anomaly": primary_raw,
                "km_hits": km_hits,
                "km_m": state.alarm_filter.m,
                "km_k": state.alarm_filter.k,
                "km_text": f"{km_hits}/{state.alarm_filter.m}",
                "first_red_t_s": round(state.first_red_t_s, 1) if state.first_red_t_s is not None else None,
                "latency_s": latency_s,
                "cpu_ms": round(cpu_ms, 2),
                "cut_time_s": state.cut_time_s,
            },
        }
