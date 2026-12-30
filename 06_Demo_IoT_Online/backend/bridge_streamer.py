# -*- coding: utf-8 -*-
"""
Doc CSV 10 kenh tu Giai doan 2 va dong goi luong phat 10 Hz (10 mau/goi),
kem du lieu xe tai & gio duoc tai dung chinh xac tu `seed` goc FEM GD2.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .config import (
    BATCH_SAMPLES,
    BRIDGE_SCENARIOS,
    FS_HZ,
    GD2_DIR,
    SENSOR_NAMES,
    WINDOW_SAMPLES,
)
from .excitation_replay import ScenarioExcitation, reconstruct_excitation


@dataclass
class BridgeScenarioData:
    scenario_id: str
    meta_cfg: dict
    t_s: np.ndarray            # (N,)
    data: np.ndarray           # (N, 10)
    excitation: ScenarioExcitation

    @property
    def n_samples(self) -> int:
        return int(self.data.shape[0])

    @property
    def duration_s(self) -> float:
        return float(self.t_s[-1]) if len(self.t_s) > 0 else 0.0

    def info_dict(self) -> dict:
        return {
            "id": self.scenario_id,
            "label": self.meta_cfg["label"],
            "short_label": self.meta_cfg["short_label"],
            "description": self.meta_cfg["description"],
            "cut_time_s": self.meta_cfg["cut_time_s"],
            "damage_type": self.meta_cfg["damage_type"],
            "expected_alarm": self.meta_cfg["expected_alarm"],
            "duration_s": round(self.duration_s, 1),
            "n_vehicles": self.excitation.n_vehicles,
            "total_load_kN": self.excitation.total_load_kN,
            "wind_rms_kN_m": self.excitation.wind_rms_kN_m,
            "temp_C": self.excitation.temp_C,
            "f1_4030_true_hz": self.excitation.f1_4030_true_hz,
            "seed": self.excitation.seed,
        }


def load_bridge_scenario(scenario_id: str) -> BridgeScenarioData:
    if scenario_id not in BRIDGE_SCENARIOS:
        raise KeyError(f"Kich ban khong hop le: '{scenario_id}'. Hop le: {list(BRIDGE_SCENARIOS.keys())}")
    cfg = BRIDGE_SCENARIOS[scenario_id]
    csv_path = GD2_DIR / cfg["rel_csv"]
    if not csv_path.exists():
        raise FileNotFoundError(f"Khong tim thay tep du lieu GD2: {csv_path}")

    df = pd.read_csv(csv_path)
    t_s = df["t_s"].to_numpy(dtype=np.float64)
    data = df[SENSOR_NAMES].to_numpy(dtype=np.float64)
    duration_s = float(len(t_s) / FS_HZ)
    excitation = reconstruct_excitation(scenario_id, cfg["rel_csv"], duration_s=duration_s)
    return BridgeScenarioData(
        scenario_id=scenario_id,
        meta_cfg=cfg,
        t_s=t_s,
        data=data,
        excitation=excitation,
    )


def build_tick_packet(
    scen: BridgeScenarioData,
    start_idx: int,
    end_idx: int,
    batch_size: int = BATCH_SAMPLES,
) -> dict:
    """Dong goi 1 goi 10 Hz (0.1 s) gom gia tri song tieu bieu + vi tri xe & gio."""
    chunk = scen.data[start_idx:end_idx]
    t_end = float(scen.t_s[end_idx - 1])
    # Trung binh 10 mau (0.1 s) de ve song cuon 10 Hz sac net, it bang thong
    # Kem gia tri dinh tuyet doi de khong mat xung giat luc dut day 45.0 s
    def _rep(col_idx: int) -> float:
        seg = chunk[:, col_idx]
        idx_max = int(np.argmax(np.abs(seg)))
        return round(float(seg[idx_max]), 5)

    # 2=ay_main_1q, 3=ay_main_mid, 8=at_cab_4030, 9=at_cab_4020, 1=ax_T2_top
    exc = scen.excitation.get_snapshot(t_end)
    return {
        "type": "tick",
        "scenario": scen.scenario_id,
        "t_s": round(t_end, 2),
        "sample_idx": int(end_idx),
        "total_samples": scen.n_samples,
        "duration_s": round(scen.duration_s, 1),
        "waveforms": {
            "at_cab_4030": _rep(8),
            "at_cab_4020": _rep(9),
            "ay_main_mid": _rep(3),
            "ax_T2_top": _rep(1),
        },
        "excitation": exc,
    }


def build_preroll_waveforms(scen: BridgeScenarioData, n_samples: int = WINDOW_SAMPLES) -> list[dict]:
    """Xuat cac diem 10 Hz trong 15 s cuoi cua doan pre-roll (t=15..30 s) de chart khong trong."""
    start = max(0, n_samples - int(15.0 * FS_HZ))
    pts: list[dict] = []
    for i in range(start, n_samples, BATCH_SAMPLES):
        j = min(n_samples, i + BATCH_SAMPLES)
        pts.append(build_tick_packet(scen, i, j))
    return pts
